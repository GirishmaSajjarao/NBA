import time,hashlib,secrets,io
from pathlib import Path
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from api import app
from src import tables,access
from collections import defaultdict,deque

@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(access,"rates",defaultdict(deque))

def signed():
    c=TestClient(app)
    data=dict(name="test"+secrets.token_hex(4),password=secrets.token_urlsafe(24))
    for op in ("register","login"):assert c.post("/auth/"+op,json=data).is_success
    return c

def manifest(name,b):
    return dict(filename=name,workspace="Demo",size=len(b),sample=100,hashes=[
        hashlib.sha256(b[i:i+tables.CHUNK]).hexdigest() for i in range(0,len(b),tables.CHUNK)])

def send(c,name,b,sheet=0):
    m=c.post("/tables/start",json=dict(manifest(name,b),sheet=sheet)).json()
    url="/tables/"+m["id"]
    for i in range(0,len(b),tables.CHUNK):
        assert c.post(url+"/part/"+str(i//tables.CHUNK),files={"file":("piece",b[i:i+tables.CHUNK])}).is_success
    c.post(url+"/finish",json={}).raise_for_status()
    for _ in range(500):
        m=c.get(url+"/status").json()
        if m["state"] in ("ready","failed"):return m
        time.sleep(.04)
    pytest.fail("processing did not finish")

@pytest.mark.parametrize("ext",["xls","xlsx","csv","parquet","json"])
def test_formats(ext):
    c=signed()
    d=pd.DataFrame({"x":range(201),"remark":["alpha company record"]*201})
    count=201
    if ext=="xls":b=Path("sample_data/K_legacy.xls").read_bytes();count=2  # workbook has one header plus two records
    elif ext=="xlsx":
        with io.BytesIO() as buf:
            with pd.ExcelWriter(buf,engine="openpyxl") as w:
                d.head().to_excel(w,index=False,sheet_name="First")
                d.to_excel(w,index=False,sheet_name="Second")
            b=buf.getvalue()
    elif ext=="parquet":b=d.to_parquet(index=False)
    elif ext=="json":b=d.to_json(orient="records").encode()
    else:b=d.to_csv(index=False,sep=";").encode()
    m=send(c,"table."+ext,b,int(ext=="xlsx"))
    assert m["state"]=="ready",m.get("error")
    assert m["rows"]==count and m["info"]["analyzed"]==min(100,count)
    assert m["info"]["sha256"]==hashlib.sha256(b).hexdigest()
    assert len(c.get("/tables/"+m["id"]+"/preview").json())==min(count,25)
    s=c.post("/project",json=dict(workspace="Demo",version=m["version"]))
    assert s.is_success and s.json()["source_table"]["total"]==count

def test_integrity_resume_and_isolation(monkeypatch):
    monkeypatch.setattr(tables,"CHUNK",10)
    c=signed()
    b=b"user_email,number\nx@example.com,1\nx@example.com,1\ny@example.com,\n"
    q=manifest("private.csv",b)
    url="/tables/"+c.post("/tables/start",json=q).json()["id"]
    assert signed().get(url+"/status").status_code==404
    assert TestClient(app).get(url+"/status").status_code==401
    assert c.post(url+"/part/0",files=dict(file=b"corrupt")).status_code==422
    assert c.post(url+"/part/1",files=dict(file=b[10:20])).status_code==409
    assert c.post(url+"/part/0",files=dict(file=b[:10])).is_success
    assert c.post("/tables/start",json=q).json()["offset"]==10
    assert c.post(url+"/finish",json={}).status_code==422
    m=send(c,"private.csv",b)
    assert m["info"]["duplicates"]==1 and m["info"]["missing"]["number"]==1
    assert c.get(url+"/preview").json()[0]["values"]["user_email"]=="Masked"
    assert signed().get(url+"/preview").status_code==404

def test_malformed_and_limits(monkeypatch):
    c=signed()
    assert send(c,"bad.csv",b"a,b\n1,2\n1,2,3\n")["state"]=="failed"
    assert c.post("/tables/start",json=manifest("bad.exe",b"x")).status_code==422
    assert c.post("/tables/start",json=dict(manifest("big.csv",b"x"),size=tables.SIZE+1)).status_code==413
    monkeypatch.setattr(tables,"ROWS",2)
    assert send(c,"long.csv",b"a,b\n1,2\n1,2\n1,2\n")["state"]=="failed"

def test_cancel():
    c=signed()
    url="/tables/"+c.post("/tables/start",json=manifest("file.csv",b"a,b\n1,2\n")).json()["id"]
    assert c.post(url+"/cancel",json={}).is_success
    assert c.get(url+"/status").status_code==404

def test_local_learning_and_recovery():
    from benchmark32 import generate
    from tempfile import TemporaryDirectory
    c=signed()
    with TemporaryDirectory() as temp:
        p=Path(temp)/"sample.csv"
        generate(p,2000)
        m=send(c,p.name,p.read_bytes())
    q=dict(workspace="Demo",version=m["version"])
    j=c.post("/train",json=dict(q,approved=True,objective=dict(target="outcome",features=["units","amount"],objective="Classification",trials=0))).json()
    for _ in range(500):
        status=c.post("/job/"+j["id"],json={}).json()
        if status["state"] not in ("running","queued"):break
        time.sleep(.1)
    assert status["state"]=="ready",status
    q["version"]=status["version"]
    q.update(c.post("/run",json=dict(q,op="activate",approved=True)).json())
    for route in ["local","score"]:
        m=c.post("/tables/"+route,json=q).json()
        url="/tables/"+m["id"]
        if route=="score":
            c.post(url+"/cancel",json={})
        for _ in range(500):
            m=c.get(url+"/status").json()
            if m["state"]=="paused":c.post("/tables/"+route,json=q)
            if m["state"] in ("failed","ready"):break
            time.sleep(.06)
        assert m["state"]=="ready" and m["scored"]==200,m
        assert len(c.get(url+"/results").json())==25
        assert c.post(url+"/review?row=1&decision=Approve",json={}).is_success
        assert len(c.get(url+"/download").text.splitlines())==200
        assert signed().get(url+"/download").status_code==404
        if route=="local":
            assert sum(m["counts"].values())==2000
