"""The guided interview is a sequence of real, revisioned operations."""
from pathlib import Path
from uuid import uuid4
from .orchestrator import ingest,commit
from .loader import load
from .cleaning import clean
from .workflow import Objective,Mission,supervise
from . import rag,advanced
from .laboratory import lab
from .utils import now
from .nlp_keywords import keywords
from .insights import dossier

STAGES=["Discovery","Cleaning","Language","AutoML","Activation","Retrieval","Agents","Policy and decisions","Explanation","Human review","Evaluation"]
POLICY="Synthetic training procedure. Request records when a claim requires coverage verification. Review coding when a coding discrepancy requires a documented check. Every proposed step needs human review. Confirm payer requirements separately."

def start():
    s={}
    name="demo_healthcare.csv"
    ingest(s,name,load(name,Path("sample_data",name).read_bytes()))
    s["demo"]=[dict(stage=STAGES[0],result=dict(rows=len(s["raw"]),roles=s["profile"].role.to_dict(),pending=int(s["raw"].outcome.isna().sum()),purpose="Forecast delayed claims from information available during processing."))]
    return "RCM "+uuid4().hex[:6],s

def advance(s,stage,approved=False,review="",reviewer="",comment=""):
    i=len(s.get("demo",[]))
    if not 0<i<len(STAGES) or STAGES[i]!=stage:raise ValueError("Refresh and select the current demo step")
    if i in (3,4,7,9) and not approved:raise ValueError("Approve the current operation first")
    def mission(goal):
        run=supervise(s,goal)
        if run["state"]=="failed":raise ValueError(run["error"])
        s.setdefault("runs",[]).append(run)
        return run
    if i==1:
        s["data"],audit=clean(s["raw"],s["profile"].role.to_dict(),method="Median")
        s["audit"]=audit
        result=dict(before=audit["before"],after=audit["after"],scope="Exploration only. Training uses original observations.")
    elif i==2:
        terms=keywords(s["data"].remarks)
        s["nlp"]={"remarks":terms}
        result=terms[["phrase","documents","weight"]].head(6).to_dict("records")
    elif i==3:
        cfg=Objective(objective="Classification",target="outcome",entity="entity_id",features=["elapsed","severity","channel","remarks"],trials=3)
        mission(Mission(mode="train",objective=cfg,approved=True))
        m=s["candidate"]
        result=dict(winner=m["winner"],split=m["split"],trials=m["trials"],test_macro_F1=m["metrics"]["macro_F1"],limitations=m["warnings"])
    elif i==4:
        m=s.pop("candidate")
        s["cfg"]=m["config"]
        commit(s,"model",m)
        result=dict(active=m["version"],predictors=m["roles"])
    elif i==5:
        name="Synthetic claims procedure"
        s["documents"]={name:dict(version=1,chunks=[POLICY])}
        s["doc_versions"]={name:1}
        rag.rebuild(s)
        result=rag.retrieve(s["index"],"coverage verification records",source=name)
        if not result:raise ValueError("Procedure evidence was not found")
    elif i==6:
        run=mission(Mission(query="coverage verification"))
        result=[{k:e[k] for k in ("agent","tool","status","ms")} for e in run["trace"]]
    elif i==7:
        s["policy_config"]=dict(action="historical_action",outcome="outcome",desired="On time")
        s["policies"]=[dict(label="Delayed",name=a,step="Confirm the documented reason with a reviewer",field=None,order=1,cost=c,benefit=30,budget=12,enabled=True) for a,c in [("Request records",5),("Review coding",8)]]
        mission(Mission(mode="decide",approved=True))
        pos=next((j for j,r in enumerate(s["records"]) if r.get("alternatives")),0)
        s["demo_row"]=pos
        s["demo_workflow"]=s["records"][pos]["workflow_id"]
        result=dict(generated=len(s["records"]),selected=s["records"][pos]["record_id"],ranking=s["records"][pos].get("eligibility"))
    elif i==8:
        position=s["demo_row"]
        s["demo_shap"]=advanced.explain(s["model"],s["inputs"].iloc[[position]])
        result=dict(record=s["records"][position]["record_id"],baseline=s["demo_shap"]["baseline"],score=s["demo_shap"]["score"],note="Expand the decision dossier for contributions and evidence.")
    elif i==9:
        if review not in ("Approve","Reject"):raise ValueError("Select a review decision")
        r=s["records"][s["demo_row"]]
        result=dict(record_id=r["record_id"],workflow_id=r["workflow_id"],status=review,action=r["recommended_action"] if review=="Approve" else "",reviewer=reviewer,comment=comment,at=now())
        s["reviews"].append(result)
    else:
        check=lab(s,"evaluate","",False)
        s.setdefault("checks",[]).append(check)
        result=dict(scores=check["scores"],passed=check["passed"],total=check["total"],cases=check["cases"])
    s["demo"].append(dict(stage=stage,result=result))
    return s
