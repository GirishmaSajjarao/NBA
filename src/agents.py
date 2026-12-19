from time import monotonic
from uuid import uuid4
from pydantic import BaseModel, Field
from .intelligence import search, sources
from .profiling import profile
from .discovery import discover

class Goal(BaseModel):
    query:str=Field(max_length=1000)

def validate(rows):
    failures=[]
    for r in rows:
        probs=list(r["predicted_probabilities"].values())
        if not r["evidence"] or (probs and (not all(0<=p<=1 for p in probs) or abs(sum(probs)-1)>1e-5)):
            failures.append(r["record_id"])
    return dict(checked=len(rows),failures=failures)

def execute(s,query="",progress=lambda i,n:None):
    goal=Goal(query=query)
    d=s["raw"]
    state={}
    trace=[]
    started=monotonic()
    tools={
        "schema":lambda: s["profile"].role.value_counts().to_dict(),
        "audit":lambda:profile(d),
        "nulls":lambda:d.isna().sum().nlargest(5).to_dict(),
        "summary":lambda:d.describe(include="all").iloc[:5,:12].astype(str).to_dict(),
        "leakage":lambda:dict(exclude=s["profile"].index[s["profile"].role.isin(["identifier","constant","ignore"])].tolist(),target=s.get("cfg",{}).get("target")),
        "validation":lambda:s["model"]["split"],
        "targets":lambda:s["targets"].head().to_dict("records"),
        "retrieve":lambda:search(sources(s),goal.query),
        "eligibility":lambda:dict(approved=list(s.get("rules",{})),flags=sum(r["requires_human_review"] for r in s.get("records",[]))),
        "attribution":lambda:s["model"]["importance"],
        "check":lambda:validate(s.get("records",[]))}
    permissions={"Discovery":["schema"],"Quality":["audit"],"EDA":["nulls","summary"],
                 "Features":["leakage"],"ML":["validation","targets"],"NLP":["retrieve"],
                 "Decision":["eligibility"],"Explanation":["attribution"],"QA":["check"]}
    for i,(agent,allowed) in enumerate(permissions.items()):
        if monotonic()-started>30:
            trace.append(dict(agent=agent,status="budget exceeded"))
            break
        if agent=="NLP" and not goal.query or agent=="Explanation" and "model" not in s:
            continue
        tool=allowed[0]
        if agent=="EDA" and not state.get("audit",{}).get("missing") or agent=="ML" and "model" not in s:
            tool=allowed[1]
        progress(i,agent)
        for attempt in range(2):
            t=monotonic()
            event=dict(agent=agent,tool=tool,attempt=attempt+1,source=s.get("dataset_id"))
            try:
                if tool not in allowed:
                    raise PermissionError(tool)
                state[tool]=tools[tool]()
                event.update(status="complete",evidence=state[tool])
            except Exception as exc:
                event.update(status="failed",error=str(exc)[:200])
            event["ms"]=round(1000*(monotonic()-t),2)
            trace.append(event)
            if event["status"]=="complete":
                break
    return dict(id=uuid4().hex,trace=trace)
