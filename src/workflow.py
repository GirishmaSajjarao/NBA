"""Bounded state machine shared by REST training, investigation and decisions."""
import json,time,uuid,os,re
from typing import Literal
from pydantic import BaseModel,Field,ConfigDict
from . import rag
from .profiling import profile
from .nlp_keywords import keywords
from .agents import validate
from .intelligence import answer,neighbors
from .recommendation_engine import recommend
from .orchestrator import commit,save_records
from .automl import train
from .utils import now
import pandas as pd,numpy as np

class Objective(BaseModel):
    model_config=ConfigDict(extra="forbid")
    objective:Literal["Classification","Historical action","Next event","Regression"]
    target:str
    features:list[str]=Field(max_length=100)
    time:str|None=None
    entity:str|None=None
    trials:int=Field(default=3,ge=0,le=30)
    trees:int=Field(default=100,ge=30,le=300)
    bins:bool=False
    frequency:bool=False
    families:list[Literal["linear","svm","forest","extra","gradient","xgboost","lightgbm","catboost"]]=Field(default_factory=list,max_length=8)
    def config(self,s):
        cfg=self.model_dump()
        fields=cfg.pop("features")
        if self.objective=="Next event":
            if not self.time or not self.entity:raise ValueError("Choose entity and timestamp")
            fields=[]
        elif not fields:raise ValueError("Confirm available features")
        cfg["roles"]={c:s["profile"].at[c,"role"] for c in fields}
        if any(v not in ["numeric","category","boolean","date","datetime","text"] for v in cfg["roles"].values()):
            raise ValueError("Remove identifiers, ignored or unsupported fields")
        return cfg

class Option(BaseModel):
    name:str=Field(min_length=1,max_length=120)
    step:str=Field(min_length=1,max_length=400)
    label:str
    order:int=Field(ge=1,le=100)
    field:str|None=None
    equals:str=""
    cost:float|None=Field(default=None,ge=0,allow_inf_nan=False)
    benefit:float|None=Field(default=None,ge=0,allow_inf_nan=False)
    budget:float|None=Field(default=None,ge=0,allow_inf_nan=False)
    enabled:bool=True

def top_three(scores):
    if len(scores)<=3:return np.argsort(-scores)
    selected=np.argpartition(-scores,2)[:3]
    return selected[np.argsort(-scores[selected])]

def enrich(m,x,rows):
    if not m:return
    from sklearn.metrics.pairwise import cosine_similarity
    prep=m["pipe"][0]
    ref=m["reference"].head(5000)
    matrix=prep.transform(ref)
    states=x.astype(str).to_dict('records')
    for start in range(0,len(x),100):
        sims=cosine_similarity(prep.transform(x.iloc[start:start+100]),matrix)
        for j,scores in enumerate(sims):
            r=rows[start+j]
            r["similar_cases"]=[dict(index=str(ref.index[i]),similarity=round(float(scores[i]),5),
                observed=str(m["training_labels"].loc[ref.index[i]])) for i in top_three(scores) if scores[i]>0]
            r["current_state"]={c:str(v)[:240] for c,v in states[start+j].items()}
            if not r["similar_cases"]:r["requires_human_review"]=True

def decide(s):
    m=s.get("model")
    x=m["pending"] if m else s["raw"]
    if x.empty:raise ValueError("No pending records. Supply an unlabeled batch.")
    if len(x)>5000:raise ValueError("Split decisions into batches of up to 5000")
    texts=[c for c,r in (m["roles"] if m else s["profile"].role.to_dict()).items() if r=="text"]
    rows=recommend(x,m,s.get("rules"),texts=texts,force=True)
    enrich(m,x,rows)
    save_records(s,x,rows,s["raw"].loc[x.index])
    return dict(count=len(rows),workflow=rows[0]["workflow_id"])

class Mission(BaseModel):
    mode:Literal["inspect","train","decide","report"]="inspect"
    query:str=Field(default="",max_length=1000)
    objective:Objective|None=None
    approved:bool=False

def supervise(s,goal,stop=lambda:False,progress=None):
    run=dict(id=uuid.uuid4().hex,at=now(),trace=[],state="running")
    trace=run["trace"]
    d=s["raw"]
    deadline=time.monotonic()+180
    roles=s["profile"].role
    text=roles.index[roles=="text"].tolist()
    def fit():
        import psutil
        cfg=goal.objective.config(s)
        if s.get("source_table"):
            if cfg["objective"]=="Next event" and s["source_table"]["sampled"]:
                raise ValueError("Sequence training needs complete histories. Use a complete table within the sample limit.")
            cfg["streamed"]=True
            if os.getenv("RENDER_EXTERNAL_HOSTNAME") and cfg.get("trials",0)>5:
                raise ValueError("Hosted optimization supports up to five trials per run.")
        budget=420*1024**2 if os.getenv("RENDER_EXTERNAL_HOSTNAME") else 3_000_000_000
        candidate=train(d,cfg,seconds=120,progress=progress,stop=lambda:stop() or time.monotonic()>deadline or psutil.Process().memory_info().rss>budget)
        s["candidate"]=candidate
        return dict(candidate=candidate["version"],winner=candidate["winner"],activation="approval required")
    def evaluate():
        m=s.get("candidate") if goal.mode=="train" else s.get("model")
        return dict(model=m["version"],split=m["split"],metrics=m["metrics"],warnings=m["warnings"])
    def report():
        return dict(dataset=s["name"],quality=profile(d),reviews=len(s.get("reviews",[])),decisions=len(s.get("records",[])),limitations="Associations only.")
    tools={
        "Supervisor":("route",lambda:dict(mode=goal.mode,has_model="model" in s,source=s["dataset_id"])),
        "Discovery":("roles",lambda:roles.to_dict()),
        "Quality":("profile",lambda:profile(d)),
        "Statistics":("describe",lambda:d.iloc[:5000,:20].describe(include="all").astype(str).to_dict()),
        "Features":("screen",lambda:dict(objective=goal.objective.config(s) if goal.objective else s.get("cfg"),candidates=s["targets"].head().to_dict("records"))),
        "NLP":("terms",lambda:keywords(d[text[0]].head(1000)).head(8).to_dict("records")),
        "Knowledge":("retrieve",lambda:rag.retrieve(s.get("index") or rag.index(rag.sources(s)),goal.query)),
        "ML":("fit",fit),
        "Evaluation":("holdout",evaluate),
        "Explanation":("importance",lambda:(s["candidate"] if goal.mode=="train" else s["model"])["importance"]),
        "Action":("generate",lambda:decide(s)),
        "QA":("validate",lambda:validate(s.get("records",[]))),
        "Report":("summarize",report)}
    plan=["Supervisor","Discovery","Quality","Statistics","Features"]
    if text:plan+=["NLP"]
    if goal.query:plan+=["Knowledge"]
    if goal.mode=="train":plan+=["ML"]
    if goal.mode=="train" or "model" in s:plan+=["Evaluation","Explanation"]
    if goal.mode=="decide":plan+=["Action"]
    if goal.mode=="decide" or "records" in s:plan+=["QA"]
    plan+=["Report"]
    for role in plan:
        name,fn=tools[role]
        if role in ("ML","Action") and not goal.approved:
            run["state"]="awaiting approval"
            break
        for attempt in range(1,3):
            if stop() or time.monotonic()>deadline:raise InterruptedError("Workflow cancelled or expired")
            t=time.monotonic()
            event=dict(agent=role,tool=name,attempt=attempt,source=s["dataset_id"])
            trace.append(event)
            try:
                evidence=fn()
                if role=="QA" and evidence["failures"]:raise ValueError("Invalid decision evidence")
                event.update(status="complete",evidence=evidence)
                break
            except Exception as error:
                event.update(status="failed",error=str(error)[:220])
                if attempt==2 or role in ("ML","Action") or isinstance(error,InterruptedError):
                    run.update(state="failed",error=str(error)[:220])
                    return run
            finally:event["ms"]=round(1000*(time.monotonic()-t),1)
    else:run["state"]="human review" if goal.mode=="decide" else "completed"
    return run

def copilot(s,q,versions):
    lower=q.lower()
    m=s.get("model")
    tool="lookup"
    result=None
    if "version" in lower:
        tool="versions"
        result=versions[:10]
    elif "report" in lower:
        tool="report"
        result=supervise(s,Mission(mode="report"))["trace"][-1].get("evidence")
    elif "model" in lower and m:
        tool="compare"
        result=dict(top=m["comparison"].sort_values("score",ascending=m["split"]["metric"]=="MAE").head(3).to_dict("records"),metric=m["split"]["metric"],limitations=m["warnings"])
    elif "quality" in lower or "missing" in lower:
        tool="quality"
        result=dict(summary=profile(s["raw"]),nulls=s["raw"].isna().sum().nlargest(8).to_dict())
    elif "review" in lower or "escalat" in lower:
        tool="queue"
        done={v["record_id"] for v in s.get("reviews",[])}
        result=[r["record_id"] for r in s.get("records",[]) if r["requires_human_review"] and r["record_id"] not in done][:80]
    else:
        for r in s.get("records",[]):
            if r["record_id"].lower() in re.findall(r"[\w-]+",lower):
                result=dict(reason=r["rationale"],cases=r.get("similar_cases"),evidence=r["evidence"])
                tool="decision"
                break
    if result is None:
        tool="retrieval"
        result=rag.grounded(rag.retrieve(s.get("index") or rag.index(rag.sources(s)),q))
    return dict(tool=tool,answer=result,source=s["dataset_id"],at=now())
