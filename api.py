"""Loopback companion API for local integrations."""
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from src.vault import catalog,restore
from src.intelligence import answer
from src.agents import execute
from src.batch_predict import batch
from src.policy import apply
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.encoders import jsonable_encoder
import numpy as np
import os

app=FastAPI(title="NEXTGEN AI",version="3.2.0")
hosted = os.getenv("RENDER_EXTERNAL_HOSTNAME")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1","localhost"] + ([hosted] if hosted else ["testserver"]))

@app.get("/healthz", include_in_schema=False)
def ready():
    if not Path("web/dist/index.html").is_file():
        raise HTTPException(503, "Frontend unavailable")
    with access.database() as db:
        db.execute("SELECT 1 FROM users LIMIT 1")
    return {"status": "ok"}

from fastapi import APIRouter,Depends
from fastapi.responses import JSONResponse
from src import access
import time

@app.middleware("http")
async def guard(request,call_next):
    if request.method=="POST":
        if request.headers.get("origin") not in (None,f"https://{hosted}" if hosted else str(request.base_url).rstrip("/")) or request.headers.get("sec-fetch-site")=="cross-site":
            return JSONResponse({"detail":"Same-origin requests only"},403)
        limit=5 if request.url.path.startswith("/tables/") else min(27,int(os.getenv("MAX_MB","25"))+2)
        if int(request.headers.get("content-length","0") or 0)>limit*1024**2:
            return JSONResponse({"detail":f"Request exceeds {limit} MiB. Use Datasets for verified 4 MiB uploads. For large predictions use the stored table queue."},413)
    if request.method=="POST" and "content-length" not in request.headers and request.headers.get("transfer-encoding"):
        return JSONResponse({"detail":"Use a bounded upload with Content-Length"},411)
    response=await call_next(request)
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    if request.method=="POST" or getattr(request.state,"owner",None):
        with access.database() as db:
            db.execute("INSERT INTO audit VALUES(?,?,?,?)",(time.time(),getattr(request.state,"owner",None),request.url.path[:96],response.status_code))
    return response

async def invalid(request,exc):
    return JSONResponse({"detail":str(exc)[:300] if isinstance(exc,ValueError) else "Choose a valid field, record and active model first."},422)
for error in [ValueError,KeyError,IndexError,TypeError]:
    app.add_exception_handler(error,invalid)
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler

@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    if request.url.path.startswith("/auth/"):
        return JSONResponse({"detail":"Complete the required account fields."},422)
    return await request_validation_exception_handler(request,exc)

app.include_router(access.router)
secure=APIRouter(dependencies=[Depends(access.authorize)])

@secure.get("/me")
def me():return access.principal.get()

@secure.get("/audit")
def audit():
    access.admin()
    with access.database() as db:
        return db.execute("SELECT * FROM audit ORDER BY stamp DESC LIMIT 150").fetchall()

class Query(BaseModel):
    workspace:str=Field(min_length=1,max_length=60)
    version:int=Field(gt=0)
    question:str=Field(default="",max_length=1000)

def state(q):
    try:
        s=restore(q.workspace,q.version)
    except ValueError:
        raise HTTPException(404,"Unknown or invalid revision")
    if "raw" not in s:
        raise HTTPException(409,"Import a dataset first")
    return s

@secure.get("/versions")
def versions():
    return catalog()

@secure.post("/ask")
def ask(q:Query):
    return {"answer":answer(state(q),q.question)}

@secure.post("/investigate")
def investigate(q:Query):
    return jsonable_encoder(execute(state(q),q.question),custom_encoder={np.int64:int,np.float64:float})

class Batch(Query):
    rows:list[dict[str,str|float|bool|None]]=Field(min_length=1,max_length=500)

@secure.post("/predict")
def predict(q:Batch):
    import pandas as pd
    s=state(q)
    if "model" not in s:
        raise HTTPException(409,"Activate a model first")
    try:
        frame=pd.DataFrame(q.rows)
        x,rows,notes=batch(s["model"],frame,s.get("rules"),s.get("threshold",.7))
        from src.orchestrator import save_records
        save_records(s,x,rows,frame.loc[x.index])
        return dict(records=rows,notes=notes)
    except (KeyError,ValueError,TypeError) as e:
        raise HTTPException(422,str(e)[:200])


@secure.post("/overview")
def overview(q:Query):
    from src.profiling import profile
    import pandas as pd
    s=state(q)
    m=s.get("model",{})
    rows=s.get("records",[])
    done={r["record_id"] for r in s.get("reviews",[])}
    return dict(name=s["name"],profile=profile(s["data"]),
        fields=s["profile"].reset_index()[["field","role","missing_pct","unique"]].to_dict("records"),
        history=s["log"],model=m.get("winner"),version=m.get("version"),
        metric=m.get("split",{}).get("metric"),test=m.get("metrics",{}).get("macro_F1",m.get("metrics",{}).get("MAE")),
        comparison=m["comparison"].to_dict("records") if m else [],
        active=sum(r["requires_human_review"] and r["record_id"] not in done for r in rows),
        actions=pd.Series([r["recommended_action"] for r in rows],dtype=str).value_counts().to_dict(),
        agents=[r["trace"][-1]["status"] for r in s.get("runs",[]) if r["trace"]],
        qa=[dict(suite=r["suite"],exit=r["exit_code"]) for r in s.get("qa",[])]+[dict(suite=r["suite"],exit=0 if r["passed"]==r["total"] else 1) for r in s.get("checks",[])],
        decisions=len(rows),predictions=sum(r["ml_predicted_action"] is not None for r in rows))

@secure.get("/studio")
def studio():
    if hosted: raise HTTPException(404,"Streamlit is local only")
    import os
    from fastapi.responses import RedirectResponse
    port=int(os.getenv("NEXTGEN_STUDIO_PORT","8501"))
    return RedirectResponse(f"http://127.0.0.1:{port}")

from src.routes import router
from src.extensions import router as extension_router
secure.include_router(extension_router)
secure.include_router(router)
app.include_router(secure)
from src.tables import router as tables_router
app.include_router(tables_router)
from fastapi.staticfiles import StaticFiles
from pathlib import Path
if Path("web/dist").is_dir():
    app.mount("/",StaticFiles(directory="web/dist",html=True),name="dashboard")
