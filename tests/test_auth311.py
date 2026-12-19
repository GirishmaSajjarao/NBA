import re,secrets,sqlite3
from collections import defaultdict,deque
from fastapi.testclient import TestClient
import pytest
from api import app
from src import access

@pytest.fixture
def account(monkeypatch):
    monkeypatch.setattr(access,"rates",defaultdict(deque))
    monkeypatch.delenv("SMTP_HOST",raising=False)
    password=secrets.token_urlsafe(24)
    return TestClient(app),dict(full_name="Demo User",name="Analyst",email=" User+demo@EXAMPLE.com ",
                                password=password,confirm_password=password)

def test_dual_login_and_isolation(account):
    c,data=account
    assert c.post("/auth/register",json=data).is_success
    for name in [" user+DEMO@example.COM ","ANALYST"]:
        r=c.post("/auth/login",json=dict(name=name,password=data["password"]))
        assert r.is_success and r.json()["name"]=="analyst" and not r.json()["email_verified"]
        assert c.get("/me").json()["email"]=="user+demo@example.com"
        assert c.post("/auth/send-code").status_code==409
        assert c.post("/auth/logout").is_success
        assert c.get("/me").status_code==401
    c.post("/auth/login",json=data)
    q=c.post("/guided/start").json()
    other=TestClient(app)
    creds=dict(name="other",password=secrets.token_urlsafe(24))
    assert other.post("/auth/register",json=creds).is_success
    assert other.post("/auth/login",json=creds).is_success
    assert other.post("/project",json=q).status_code==404
    assert not other.get("/versions").json()

@pytest.mark.parametrize("field,value",[("name","!"),("email","a@"),("email","bad@@example.com"),
    ("password","short"),("confirm_password","different"),("full_name","  ")])
def test_validation(account,field,value):
    c,data=account
    r=c.post("/auth/register",json=dict(data,**{field:value}))
    assert r.status_code==422 and data["password"] not in r.text and "pattern" not in r.text

def test_duplicates(account):
    c,data=account
    assert c.post("/auth/register",json=data).is_success
    for alt in [dict(name="ANALYST",email="other@example.com"),dict(name="other",email="user+DEMO@example.com")]:
        assert c.post("/auth/register",json=dict(data,**alt)).status_code==409

def test_original_account_contract(account):
    c,data=account
    for name in ["legacy.dot","example@example.com"]:
        creds=dict(name=name,password=data["password"])
        assert c.post("/auth/register",json=creds).is_success
        assert c.post("/auth/login",json=creds).is_success

def test_legacy_migration(account):
    c,data=account
    root=access.base()
    root.mkdir(parents=True)
    salt=secrets.token_bytes(16)
    with sqlite3.connect(root/"identity.sqlite") as db:
        db.execute("CREATE TABLE users(id INTEGER PRIMARY KEY,name TEXT UNIQUE,salt BLOB,digest BLOB,role TEXT)")
        db.execute("INSERT INTO users VALUES(42,'legacy',?,?,'admin')",(salt,access.digest(data["password"],salt)))
    assert c.post("/auth/login",json=dict(name="Legacy",password=data["password"])).is_success
    user=c.get("/me").json()
    assert user["id"]==42 and user["role"]=="admin" and user["email"] is None
    with access.database() as db:db.execute("UPDATE sessions SET expires=0")
    assert c.get("/me").status_code==401
    c.cookies.clear()
    c.cookies.set("ng3","invalid")
    assert c.get("/me").status_code==401

def test_reject_and_limit(account):
    c,data=account
    c.post("/auth/register",json=data)
    for i in range(9):
        r=c.post("/auth/login",json=dict(name="analyst",password=secrets.token_urlsafe(20)))
        assert r.status_code==(401 if i<8 else 429)
    r=c.post("/auth/register",json={"password":data["password"]})
    assert r.status_code==422 and data["password"] not in r.text

def test_mail(account,monkeypatch):
    from unittest.mock import MagicMock
    c,data=account
    monkeypatch.setenv("SMTP_HOST","mail.example.com")
    monkeypatch.setenv("SMTP_FROM","verify@example.com")
    smtp=MagicMock()
    monkeypatch.setattr(access.smtplib,"SMTP",smtp)
    c.post("/auth/register",json=data)
    c.post("/auth/login",json=data)
    assert c.post("/auth/send-code").is_success
    mail=smtp.return_value.__enter__.return_value
    mail.starttls.assert_called_once()
    code=re.search(r"\d{6}",mail.send_message.call_args.args[0].get_content())[0]
    assert c.post("/auth/verify",json={"code":"wrong"}).status_code==422
    assert c.post("/auth/verify",json={"code":code}).is_success
    assert c.get("/me").json()["email_verified"]
    assert c.post("/auth/verify",json={"code":code}).status_code==422

def test_smtp_outage(account,monkeypatch):
    from unittest.mock import MagicMock
    c,data=account
    monkeypatch.setenv("SMTP_HOST","mail.example.com")
    monkeypatch.setenv("SMTP_FROM","verify@example.com")
    monkeypatch.setattr(access.smtplib,"SMTP",MagicMock(side_effect=OSError("unavailable")))
    assert c.post("/auth/register",json=data).is_success
    assert c.post("/auth/login",json=data).is_success
    assert c.post("/auth/send-code").status_code==503
    assert not c.get("/me").json()["email_verified"]
