import secrets
from fastapi.testclient import TestClient
import api

def test_hosted_boundary(tmp_path,monkeypatch):
    monkeypatch.setenv("NEXTGEN_HOME",str(tmp_path))
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME","testserver")
    monkeypatch.setattr(api,"hosted","testserver")
    client=TestClient(api.app,base_url="https://testserver")
    assert client.get("/healthz").json()=={"status":"ok"}
    assert client.get("/healthz",headers={"host":"foreign.invalid"}).status_code==400
    data=dict(name="hostcheck",password=secrets.token_urlsafe(22))
    assert client.post("/auth/register",json=data,headers={"origin":"https://foreign.invalid"}).status_code==403
    client.headers.update({"origin":"https://testserver"})
    assert client.post("/auth/register",json=data).is_success
    assert "Secure" in client.post("/auth/login",json=data).headers["set-cookie"]
    assert client.get("/studio",follow_redirects=False).status_code==404

def test_hosted_shap(fitted,monkeypatch):
    from src.advanced import explain
    import pytest
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME","testserver")
    result=explain(fitted,fitted["pending"].head(1))
    assert result["baseline"]+sum(result["local"])==pytest.approx(result["score"],abs=1e-6)
    assert len(result["local"])==2
