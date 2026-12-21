import io,json,math,os,time,uuid,threading,contextvars
from pathlib import Path
from typing import Literal
from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter,File,Form,UploadFile,HTTPException,Response
from pydantic import BaseModel,Field
import pandas as pd,numpy as np
from . import vault,access,workflow,rag,advanced
from .loader import load
from .orchestrator import ingest,commit,save_records
from .utils import now
from .profiling import profile
from .intelligence import document,drift,sensitivity
from .recommendation_engine import recommend
from .policy import apply
from .batch_predict import batch
from .cleaning import clean
from .nlp_keywords import text_insights
from .exporter import bundle
from .workflow import Mission,Objective,Option,supervise
from .agents import validate
from .task_discovery import discover_tasks

router=APIRouter()
pool=ThreadPoolExecutor(max_workers=1)
jobs={}
mutex=threading.Lock()

def safe(x):
    if isinstance(x,(np.ndarray,np.generic)):return safe(x.tolist())
    if isinstance(x,float) and not math.isfinite(x):return None
    if isinstance(x,dict):return {str(k):safe(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)):return [safe(v) for v in x]
    if isinstance(x,(pd.Timestamp,pd.Timedelta)):return str(x)
    if x is pd.NA or x is pd.NaT:return None
    return x

class Ref(BaseModel):
    workspace:str=Field(min_length=1,max_length=60)
    version:int=Field(gt=0)
    def read(self):
        try:return vault.restore(self.workspace,self.version)
        except ValueError:raise HTTPException(404,"Unknown revision")
    def write(self,s,event):
        s["log"].append(dict(at=now(),stage=event,status="complete",parent=self.version))
        return dict(version=vault.save(self.workspace,s))

@router.get("/samples")
def samples():
    return sorted(p.name for p in Path("samples").glob("*") if p.suffix in (".csv",".xlsx",".xls"))

@router.post("/import")
def upload(workspace:str=Form(min_length=1,max_length=60),sample:str=Form(""),file:UploadFile|None=None,sheet:int=Form(0,ge=0)):
    if file:
        from config import MAX_MB
        name,b=file.filename,file.file.read(MAX_MB*1024**2+1)
        if len(b)>MAX_MB*1024**2:raise HTTPException(413,"Dataset exceeds upload limit")
    elif sample in samples():name,b=sample,(Path("samples")/sample).read_bytes()
    else:raise ValueError("Choose a sample or upload a supported table")
    s={}
    ingest(s,name,load(name,b,sheet=sheet))
    return dict(version=vault.save(workspace,s))

@router.post("/document")
def attach(workspace:str=Form(),version:int=Form(),size:int=Form(960),overlap:int=Form(160),file:UploadFile=File()):
    q=Ref(workspace=workspace,version=version)
    s=q.read()
    name=Path(file.filename).name
    chunks=document(name,file.file.read(5000001),size,overlap)
    number=s.setdefault("doc_versions",{}).get(name,0)+1
    s["doc_versions"][name]=number
    s.setdefault("documents",{})[name]=dict(version=number,chunks=[t for _,t in chunks])
    rag.rebuild(s)
    return q.write(s,"Document indexed")

def model(m):
    if not m:return None
    return dict(id=m["version"],algorithm=m["winner"],config=m["config"],seconds=m["seconds"],split=m["split"],
        warnings=m["warnings"],metrics=m["metrics"],comparison=m["comparison"].to_dict("records"),
        trials=m.get("trials",[]),importance=m["importance"],pending=len(m["pending"]),inputs=list(m["roles"]),
        classes=list(map(str,getattr(m["pipe"],"classes_",[]))))

@router.post("/project")
def project(q:Ref):
    s=q.read()
    d=s["data"]
    preview=d.head(12).copy()
    for c in preview:
        if s["profile"].at[c,"sensitive"]:preview[c]="Masked"
    texts=[c for c in d if s["profile"].at[c,"role"]=="text"]
    rows=s.get("records",[])
    last=s.get("runs",[])
    from .guided import STAGES
    from .planner import configured
    steps=s.get("demo",[])
    return safe(dict(source_table=s.get("source_table"),demo=steps,stages=STAGES,demo_row=s.get("demo_row"),provider_available=configured(),dataset=s["dataset_id"],preview=preview.astype(str).to_dict("records"),quality=profile(d),
        original=profile(s["raw"]),fields=s["profile"].reset_index().to_dict("records"),targets=s["targets"].to_dict("records"),
        tasks=s.get("tasks",discover_tasks(d,s["profile"],s.get("targets"))).copy(),
        summary=d.describe(include="all").T.astype(str).reset_index().to_dict("records")[:100],
        correlation=d.select_dtypes("number").iloc[:,:20].corr().round(3).to_dict(),texts=texts,
        model=model(s.get("model")),candidate=model(s.get("candidate")),policies=s.get("policies",[]),policy=s.get("policy_config"),
        runs=last[-3:],reviews=s.get("reviews",[]),chat=s.get("dialog",[])[-15:],qa=s.get("checks",[])[-10:],
        records=[{k:r.get(k) for k in ["record_id","recommended_action","priority","ml_predicted_action","ml_confidence","requires_human_review"]} for r in rows],
        documents=[dict(name=n,version=v["version"],chunks=len(v["chunks"])) for n,v in s.get("documents",{}).items()],
        semantic=(s.get("index") or {}).get("vectors") is not None))

class Training(Ref):
    objective:Objective
    approved:bool

def worker(q,job):
    try:
        job["state"]="running"
        s=q.read()
        result=supervise(s,Mission(mode="train",objective=q.objective,approved=True),job["stop"].is_set,lambda fraction,name:job.update(progress=fraction,stage=name))
        s.setdefault("runs",[]).append(result)
        if job["stop"].is_set():job["state"]="cancelled";return
        if result["state"]=="failed":
            job.update(error=result["error"],state="failed",**q.write(s,"Training failure trace"))
            return
        job.update(q.write(s,"Candidate staged"))
        job["state"]="ready"
    except Exception as e:job.update(state="failed",error=str(e)[:250])

@router.post("/train")
def train(q:Training):
    if not q.approved:raise HTTPException(409,"Approve this training run first")
    owner=access.principal.get()["id"]
    with mutex:
        if any(j["owner"]==owner and j["state"] in ("queued","running") for j in jobs.values()):
            raise HTTPException(409,"Another training job is running")
        if len(jobs)>150:
            for key in list(jobs):
                if jobs[key]["state"] not in ("queued","running"):jobs.pop(key)
        key=uuid.uuid4().hex
        job=jobs[key]=dict(owner=owner,state="queued",stop=threading.Event())
        pool.submit(contextvars.copy_context().run,worker,q,job)
    return {"id":key}

@router.post("/job/{key}")
def job_status(key:str,cancel:bool=False):
    job=jobs.get(key)
    if not job or job["owner"]!=access.principal.get()["id"]:raise HTTPException(404)
    if cancel:job["stop"].set()
    return {k:v for k,v in job.items() if k not in ("owner","stop")}

class Command(Ref):
    op:Literal["clean","reset","nlp","cluster","search","index","delete","agents","activate","rollback","decide","review","policy","record","simulate","shap","monitor","ask","evaluate","qa","effect","diagnostics","compare","roles","entities"]
    text:str=Field(default="",max_length=1000)
    source:str=""
    semantic:bool=False
    method:str=""
    outlier:Literal["IQR","Z-score","MAD"]="IQR"
    clip:bool=False
    case:bool=False
    empty:bool=True
    value:str="0"
    approved:bool=False
    index:int=Field(0,ge=0)
    edits:dict[str,str|float|int]={}
    options:list[Option]=Field(default_factory=list,max_length=50)
    rerank:bool=False
    context:str|None=None

@router.post("/run")
def run(q:Command):
    s=q.read()
    d=s["raw"]
    m=s.get("model")
    op=q.op
    if op in ("activate","rollback","decide","policy","effect") and not q.approved:raise ValueError("Explicit approval required")
    if op=="clean":
        if q.method not in ("Median","Mode","Mean","Leave","KNN","Constant","ffill","bfill"):raise ValueError("Choose a supported imputation method")
        s["data"],s["audit"]=clean(d,s["profile"].role.to_dict(),method=q.method,outlier=q.outlier,clip=q.clip,
            case=q.case,duplicates=q.approved,empty=q.empty,value=q.value)
        s.pop("eda",None)
    elif op=="reset":s["data"]=d;s.pop("audit",None)
    elif op=="roles":
        from .discovery import ROLES,discover
        from .target_detection import candidates
        if q.text not in d or q.method not in ROLES:raise ValueError("Invalid field or role")
        mapping=s["profile"].role.to_dict()
        mapping[q.text]=q.method
        s["profile"]=discover(d,mapping)
        s["targets"]=candidates(d,s["profile"])
        s["tasks"]=discover_tasks(d,s["profile"],s["targets"])
        commit(s,"cfg",None)
        s.pop("index",None)
    elif op=="nlp":
        if q.text not in s["data"]:raise ValueError("Choose a text field")
        return safe(text_insights(s["data"][q.text].head(3000)))
    elif op=="entities":
        try:
            import spacy
            nlp=spacy.load("en_core_web_sm",disable=["parser","lemmatizer"])
        except (ImportError,OSError):
            raise ValueError("Install spaCy and en_core_web_sm locally before extracting named entities")
        values=d[q.text].dropna().astype(str).head(300).str.slice(0,3000)
        return [dict(index=str(i),entity=e.text,label=e.label_) for i,doc in zip(values.index,nlp.pipe(values,batch_size=16)) for e in doc.ents][:500]
    elif op=="cluster":return rag.topics(s.get("index"))
    elif op=="search":
        idx=s.get("index") or rag.index(rag.sources(s))
        hits=rag.retrieve(idx,q.text,q.method or "hybrid",source=q.source,rerank=q.rerank)
        return dict(answer=rag.grounded(hits),hits=hits)
    elif op in ("index","delete"):
        if op=="delete":s.get("documents",{}).pop(q.text,None)
        rag.rebuild(s,q.semantic)
    elif op in ("agents","decide"):
        result=supervise(s,Mission(mode="decide" if op=="decide" else "inspect",query=q.text,approved=q.approved))
        if result["state"]=="failed":raise ValueError(result["error"])
        s.setdefault("runs",[]).append(result)
    elif op=="activate":
        if not s.get("candidate"):raise ValueError("Train a candidate first")
        candidate=s.pop("candidate")
        s["cfg"]=candidate["config"]
        commit(s,"model",candidate)
    elif op=="rollback":
        s["restored_from"]=q.version
    elif op=="policy":
        if not m or m["config"]["objective"]=="Next event":raise ValueError("Select a tabular classifier")
        if q.text not in d or q.source not in d or q.text==q.source or not q.method:raise ValueError("Specify historical action, outcome and desired value")
        s["policies"]=[p.model_dump() for p in q.options]
        if q.context and (q.context not in m["roles"] or q.context in (q.text,q.source) or d[q.context].nunique()>50):
            raise ValueError("Choose a distinct categorical predictor with up to 50 values")
        s["policy_config"]=dict(action=q.text,outcome=q.source,desired=q.method,context=q.context or None)
    elif op=="review":
        if q.method not in ("Approve","Reject","Edit") or not q.edits.get("action") and q.method=="Edit":raise ValueError("Check review decision and edited action")
        r=s["records"][q.index]
        s.setdefault("reviews",[]).append(dict(record_id=r["record_id"],workflow_id=r["workflow_id"],at=now(),
            status=q.method,comment=q.text,action=q.edits.get("action") if q.method=="Edit" else r["recommended_action"] if q.method=="Approve" else "",
            taken=q.edits.get("taken"),outcome=q.edits.get("outcome"),reviewer=access.principal.get()["name"]))
    elif op=="record":return safe(s["records"][q.index])
    elif op in ("simulate","shap"):
        if not m:raise ValueError("Activate a model")
        x=s.get("inputs",m["pending"])
        if x.empty:x=m["holdout"]
        x=x.iloc[[q.index]].copy()
        if op=="shap":return advanced.explain(m,x)
        def scenario(z):
            rows=recommend(z,m,s.get("rules"),force=True)
            apply(s,z,rows)
            return dict(prediction=rows[0],inputs=z.astype(str).iloc[0].to_dict(),sensitivity=sensitivity(m,z).to_dict("records"))
        before=scenario(x)
        for c,v in q.edits.items():
            role=m["roles"][c]
            if role not in ("numeric","category","boolean"):raise ValueError("Only numeric or categorical inputs can change")
            x[c]=float(v) if role=="numeric" else str(v)
        return safe(dict(original=before,scenario=scenario(x)))
    elif op=="ask":
        reply=workflow.copilot(s,q.text,vault.catalog(q.workspace))
        s.setdefault("dialog",[]).append(dict(question=q.text,**reply))
    elif op=="effect":return safe(advanced.treatment(d,q.text,q.source))
    elif op=="compare":
        previous=vault.restore(q.workspace,q.index)
        return safe(dict(before=profile(previous["raw"]),after=profile(d),drift=drift(previous["raw"],d),previous_model=model(previous.get("model")),current=model(m)))
    elif op=="monitor":
        if not m or "inputs" not in s:raise ValueError("Score a batch or generate decisions first")
        changes=drift(m["reference"],s["inputs"])
        pred=pd.Series([r["ml_predicted_action"] for r in s["records"]])
        ref=pd.Series(m["pipe"].predict(m["holdout"]))
        labels={r["record_id"]:r["outcome"] for r in s["reviews"] if r.get("outcome")}
        actual=pd.Series([labels.get(r["record_id"]) for r in s["records"]])
        mask=actual.notna()
        reg=m["config"]["objective"]=="Regression"
        if reg:pred=pd.to_numeric(pred)
        quality=None
        if mask.any():quality=float((pd.to_numeric(actual[mask])-pred[mask]).abs().mean() if reg else (pred[mask]==actual[mask]).mean())
        baseline=m["metrics"]["MAE" if reg else "accuracy"]
        return safe(dict(features=changes,prediction_drift=drift(ref.to_frame("forecast"),pred.to_frame("forecast")),reviewed=len(labels),reviewed_metric=quality,
             metric="MAE" if reg else "Accuracy",holdout=baseline,alert=any(r["inspect"] for r in changes) or (quality is not None and (quality>baseline*1.2 if reg else quality<baseline-.1))))
    elif op=="diagnostics":
        from sklearn.base import clone
        from sklearn.metrics import f1_score,mean_absolute_error
        from .automl import split
        learning=[]
        if m["config"]["objective"]!="Next event" and not m["config"].get("time") and not m["config"].get("entity"):
            ref=m["reference"]
            labels=m["training_labels"]
            reg=m["config"]["objective"]=="Regression"
            try:
                a,b=split(labels,reg=reg)
                for fraction in [.4,.7,1.]:
                    sub=a[:int(len(a)*fraction)]
                    if labels.iloc[sub].nunique()<2:continue
                    model_fit=clone(m["pipe"]).fit(ref.iloc[sub],labels.iloc[sub])
                    estimate=model_fit.predict(ref.iloc[b])
                    score=mean_absolute_error(labels.iloc[b],estimate) if reg else f1_score(labels.iloc[b],estimate,average="macro")
                    learning.append(dict(rows=len(sub),validation=score))
            except ValueError:pass
        from sklearn.inspection import permutation_importance
        x=m["holdout"].head(300)
        imp=permutation_importance(m["pipe"],x,m["actual"].head(300),n_repeats=3,random_state=42,scoring="f1_macro" if hasattr(m["pipe"],"classes_") else "neg_mean_absolute_error")
        pipe=m["pipe"]
        prediction=pipe.predict(x)
        errors=pd.DataFrame(dict(actual=m["actual"].head(300),predicted=prediction))
        bins=[]
        if hasattr(pipe,"predict_proba"):
            scores=pipe.predict_proba(x).max(axis=1)
            bins=pd.DataFrame(dict(confidence=scores,correct=prediction==errors.actual)).groupby(np.minimum((scores*10).astype(int),9)).agg(confidence=("confidence","mean"),accuracy=("correct","mean"),count=("correct","size")).to_dict("records")
        curve=[]
        if q.text and m["roles"].get(q.text)=="numeric" and (hasattr(pipe,"predict_proba") or not hasattr(pipe,"classes_")):
            for value in pd.to_numeric(m["reference"][q.text]).quantile(np.linspace(.05,.95,10)):
                z=x.copy();z[q.text]=value
                y=pipe.predict_proba(z)[:,-1] if hasattr(pipe,"predict_proba") else pipe.predict(z)
                curve.append(dict(value=value,mean_score=y.mean()))
        return safe(dict(learning_curve=learning,importance=dict(zip(x.columns,imp.importances_mean)),calibration=bins,partial_dependence=curve,output=str(getattr(pipe,"classes_",["regression"])[-1]),errors=errors[errors.actual!=errors.predicted].head(30).to_dict("records")))
    elif op in ("qa","evaluate"):
        from .laboratory import lab
        if op=="qa":access.admin()
        check=lab(s,op,q.method,q.semantic)
        s.setdefault("checks",[]).append(check)
    return q.write(s,op)

@router.post("/batch")
def score_file(workspace:str=Form(),version:int=Form(),file:UploadFile=File()):
    q=Ref(workspace=workspace,version=version)
    s=q.read()
    d=load(file.filename,file.file.read(26*1024**2),limit=5000)
    x,records,notes=batch(s["model"],d,s.get("rules"),force=True)
    workflow.enrich(s["model"],x,records)
    save_records(s,x,records,d.loc[x.index])
    if validate(records)["failures"]:raise ValueError("Invalid batch evidence")
    return dict(**q.write(s,"batch"),notes=notes)

@router.post("/report")
def download(q:Ref,kind:str="zip"):
    s=q.read()
    if kind=="zip":return Response(bundle(s),media_type="application/zip")
    if kind in ("raw", "cleaned"):
        frame=s["raw"] if kind=="raw" else s["data"]
        return Response(frame.to_csv(index=False).encode("utf-8-sig"),media_type="text/csv",
                        headers={"Content-Disposition":f'attachment; filename="nextgen-{kind}-{s["version"] if "version" in s else q.version}.csv"'})
    if kind=="tasks":
        return Response(json.dumps(s.get("tasks",[]),ensure_ascii=False,indent=2).encode(),media_type="application/json",
                        headers={"Content-Disposition":f'attachment; filename="nextgen-tasks-{q.version}.json"'})
    from .laboratory import export
    if not s.get("checks"):raise ValueError("Run Evaluation before downloading a QA report.")
    return Response(export(s["checks"][-1],kind),media_type="application/octet-stream")
