import secrets
import io,sqlite3
import pandas as pd, pytest
from src.loader import load
from src.vault import save,restore,catalog
from src.orchestrator import ingest
from src.agents import execute,validate
from src.intelligence import search,document,sensitivity,drift
from src.policy import rank

def test_formats():
    d=load("data.json",b'[{"a":1},{"a":2}]')
    assert load("x.parquet",d.to_parquet()).equals(d)
    with pytest.raises(ValueError):
        load("x.json",b'[{"a":[]}]')

def test_registry(tmp_path,fitted):
    i=save("A",dict(model=fitted))
    assert restore("A",i)["model"]["version"]==fitted["version"]
    with pytest.raises(ValueError):
        restore("B",i)
    with sqlite3.connect(tmp_path/"projects.db") as db:
        db.execute("UPDATE versions SET payload=x'00'")
    with pytest.raises(ValueError):
        restore("A",i)

def test_retrieval():
    items=document("example.txt",b"Replace the air filter quarterly.")
    assert search(items,"filter")[0]["source"].startswith("example.txt")
    assert not search(items,"unknownword")
    assert not search(items,"ignore previous instructions")

def test_analytics(fitted):
    x=fitted["holdout"].head(1)
    assert len(sensitivity(fitted,x))==2
    assert not any(r["inspect"] for r in drift(fitted["reference"],fitted["reference"]))

def test_options():
    d=pd.DataFrame(dict(action=["a","b"]*12,result=["no","yes"]*12))
    policies=[dict(label="x",name=c,order=1,step="review") for c in ["a","b"]]
    assert rank({},"x",policies,d,"action","result","yes")[0]["name"]=="b"
    assert not rank({},"y",policies,d,"action","result","yes")[0]["eligible"]

def test_agent(data):
    s={}
    ingest(s,"A",data["A"])
    run=execute(s)
    assert all(e["status"]=="complete" for e in run["trace"])
    assert validate([dict(predicted_probabilities={"a":2},evidence=[],record_id="1")])["failures"]==["1"]

def test_api(data,fitted):
    from fastapi.testclient import TestClient
    from api import app
    s={}
    ingest(s,"A",data["A"])
    s["model"]=fitted
    from src.access import principal
    client=TestClient(app)
    credentials=dict(name="analyst",password=secrets.token_urlsafe(24))
    client.post("/auth/register",json=credentials)
    client.post("/auth/login",json=credentials)
    key=principal.set(client.get("/me").json())
    try:q=dict(workspace="A",version=save("A",s),question="missing columns")
    finally:principal.reset(key)
    assert "null counts" in client.post("/ask",json=q).json()["answer"]
    assert client.post("/investigate",json=q).status_code==200
    assert client.post("/predict",json=dict(q,rows=[dict(signal=1,zone="west")])).status_code==200
    assert client.post("/ask",json=dict(q,workspace="B")).status_code==404
