import secrets
import pytest,time,io,json
from fastapi.testclient import TestClient
from api import app
from src import rag,advanced
from src.workflow import Mission,supervise
from src.orchestrator import ingest

def user(name):
    client=TestClient(app)
    credentials=dict(name=name,password=secrets.token_urlsafe(24))
    assert client.post("/auth/register",json=credentials).status_code==200
    assert client.post("/auth/login",json=credentials).status_code==200
    return client

def post(c,url,**payload):
    response=c.post(url,json=payload)
    assert response.status_code==200,response.text[:600]
    return response.json()

def test_account():
    assert TestClient(app).get("/versions").status_code==401
    a,b=user("Alice"),user("Bobby")
    q=dict(workspace="Shared",**a.post("/import",data=dict(workspace="Shared",sample="demo_sales.csv")).json())
    assert a.post("/run",json=dict(q,op="qa",method="Unit")).status_code==403
    q.update(a.post("/document",data=q,files=dict(file=("test.txt",b"alpha confidential policy"))).json())
    assert post(a,"/run",**q,op="search",text="alpha")["hits"][0]["source"]=="test.txt v1 / 1"
    q.update(post(a,"/run",**q,op="ask",text="alpha"))
    for url in ["/project","/report","/overview","/investigate","/ask"]:
        assert b.post(url,json=q).status_code==404
    assert not b.get("/versions").json()
    q.update(post(a,"/run",**q,op="delete",text="test.txt"))
    assert not post(a,"/run",**q,op="search",text="alpha")["hits"]
    a.post("/auth/logout")
    assert a.get("/versions").status_code==401

def test_journey():
    c=user("Demo")
    q=dict(workspace="sales",**c.post("/import",data=dict(workspace="sales",sample="demo_sales.csv")).json())
    cfg=dict(target="outcome",features=["elapsed","severity","channel","remarks"],entity="entity_id",objective="Classification",trials=2)
    job=post(c,"/train",**q,approved=True,objective=cfg)
    for _ in range(500):
        status=post(c,"/job/"+job["id"])
        if status["state"] not in ("queued","running"):break
        time.sleep(.3)
    assert status["state"]=="ready",status
    q["version"]=status["version"]
    s=post(c,"/project",**q)
    assert not s["model"] and len(s["candidate"]["trials"])==2
    def change(op,**kw):
        q.update(post(c,"/run",**q,op=op,approved=True,**kw))
    other=user("SecondUser")
    assert other.post("/project",json=q).status_code==404
    assert other.post("/run",json=dict(q,op="ask",text="compare models")).status_code==404
    assert other.post("/report",json=q).status_code==404
    change("activate")
    change("policy",text="historical_action",source="outcome",method="On time",options=[dict(name="Send quote",label="Delayed",order=1,step="Review quote",cost=5,benefit=30)])
    change("decide")
    r=post(c,"/run",**q,op="record")
    assert r["similar_cases"] and r["requires_human_review"]
    change("review",method="Approve",text="checked")
    change("agents",text="quote")
    change("evaluate")
    s=post(c,"/project",**q)
    assert s["reviews"] and len(s["records"])==30 and s["qa"]
    assert post(c,"/run",**q,op="simulate",edits={"severity":.25})["scenario"]
    assert post(c,"/run",**q,op="monitor")["features"]
    for kind in ["csv","xlsx","pdf","json","zip"]:
        r=c.post("/report?kind="+kind,json=q)
        assert r.status_code==200 and len(r.content)>50

def test_shap(fitted):
    r=advanced.explain(fitted,fitted["pending"].head(1))
    assert r["baseline"]+sum(r["local"])==pytest.approx(r["score"],abs=1e-5)

def test_supervisor(data):
    s={}
    ingest(s,"sample",data["A"])
    assert supervise(s,Mission(mode="train"))["state"]=="awaiting approval"

def test_latency():
    start=time.monotonic()
    rag.benchmark()
    assert time.monotonic()-start<10

def test_relevance():
    assert rag.benchmark()[0]["hit_rate"]>0
    assert not rag.retrieve(rag.index(rag.CASES),"shipment",source="unrelated")

def test_experiment():
    d=advanced.experiment()
    r=advanced.treatment(d,"treatment","outcome")
    assert abs(r["estimate"]-d.true_effect.mean())<.3
