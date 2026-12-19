import threading
from fastapi import APIRouter,HTTPException
from pydantic import Field
from . import access,planner,vault,guided
from .insights import dossier
from .routes import Ref,safe
router=APIRouter()
demo_lock=threading.Lock()

class Plan(Ref):
    goal:planner.Goal

class Step(Ref):
    stage:str
    approved:bool=False
    review:str=""
    comment:str=Field(default="",max_length=500)

@router.post("/guided/start")
def start():
    workspace,s=guided.start()
    return dict(version=vault.save(workspace,s),workspace=workspace)

@router.post("/guided/step")
def step(q:Step):
    if not demo_lock.acquire(blocking=False):raise HTTPException(409,"Another demonstration step is running")
    try:
        s=q.read()
        if vault.catalog(q.workspace)[0]["version"]!=q.version:raise HTTPException(409,"Use the latest demo revision")
        guided.advance(s,q.stage,q.approved,q.review,access.principal.get()["name"],q.comment)
        return q.write(s,q.stage)
    finally:demo_lock.release()

@router.post("/provider/health")
def health():
    access.limit(("health",access.principal.get()["id"]),4)
    return planner.health()

@router.post("/plan")
def plan(q:Plan):
    access.limit(("planner",access.principal.get()["id"]),8)
    s=q.read()
    result=planner.run(s,q.goal)
    s.setdefault("runs",[]).append(result)
    return q.write(s,"Supervisor analysis")

@router.post("/dossier")
def details(q:Ref,index:int=0):
    if index<0:raise ValueError("Invalid row")
    return safe(dossier(q.read(),index))
