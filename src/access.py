"""Same-origin sessions. Account IDs, never caller-supplied paths, select the vault."""
import hashlib,hmac,os,secrets,sqlite3,time
from pathlib import Path
from contextvars import ContextVar
from fastapi import APIRouter,Request,Response,HTTPException
from pydantic import BaseModel,Field,SecretStr
from collections import defaultdict,deque
from threading import Lock

router=APIRouter(prefix="/auth")
principal=ContextVar("principal",default=None)
rates=defaultdict(deque)
lock=Lock()

def base():
    return Path(os.getenv("NEXTGEN_HOME","storage/v2")).parent/"accounts3" if "NEXTGEN_HOME" not in os.environ else Path(os.environ["NEXTGEN_HOME"])/"accounts3"

def database():
    root=base()
    root.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(root/"identity.sqlite",timeout=12)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT UNIQUE,salt BLOB,digest BLOB,role TEXT);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,owner INTEGER,expires REAL);
    CREATE TABLE IF NOT EXISTS audit(stamp REAL,owner INTEGER,route TEXT,status INTEGER);
    """)
    return db

def limit(key,n):
    with lock:
        q=rates[key]
        now=time.monotonic()
        while q and q[0]<now-60:q.popleft()
        if len(q)>=n:raise HTTPException(429,"Rate limit reached. Retry in a minute.")
        q.append(now)

def digest(password,salt):
    return hashlib.scrypt(password.encode(),salt=salt,n=32768,r=8,p=2,maxmem=128*1024**2)

def token(request):
    return hashlib.sha256(request.cookies.get("ng3","").encode()).hexdigest()

async def authorize(request:Request):
    with database() as db:
        row=db.execute("SELECT id,name,role FROM users JOIN sessions ON owner=id WHERE token=? AND expires>?",(token(request),time.time())).fetchone()
    if not row:raise HTTPException(401,"Sign in to continue")
    limit(("user",row[0]),360)
    request.state.owner=row[0]
    key=principal.set(dict(id=row[0],name=row[1],role=row[2]))
    try:yield
    finally:principal.reset(key)

class Credentials(BaseModel):
    name:str=Field(pattern=r"^[a-zA-Z0-9_.-]{3,48}$")
    password:SecretStr=Field(min_length=12,max_length=128)

@router.post("/register")
def register(c:Credentials,request:Request):
    limit(("register",request.client.host),12)
    salt=secrets.token_bytes(16)
    try:
        with database() as db:
            db.execute("INSERT INTO users(name,salt,digest,role) VALUES(?,?,?,'user')",(c.name.lower(),salt,digest(c.password.get_secret_value(),salt)))
    except sqlite3.IntegrityError:
        raise HTTPException(409,"Choose another account name")
    return {"registered":True}

@router.post("/login")
def login(c:Credentials,request:Request,response:Response):
    limit(("login",request.client.host),20)
    with database() as db:
        row=db.execute("SELECT id,salt,digest,role FROM users WHERE name=?",(c.name.lower(),)).fetchone()
        check=digest(c.password.get_secret_value(),row[1] if row else bytes(16))
        if not row or not hmac.compare_digest(check,row[2]):
            raise HTTPException(401,"Invalid credentials")
        raw=secrets.token_urlsafe(32)
        db.execute("DELETE FROM sessions WHERE expires<=? OR token=?",(time.time(),token(request)))
        db.execute("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(raw.encode()).hexdigest(),row[0],time.time()+28800))
        request.state.owner=row[0]
        response.set_cookie("ng3",raw,httponly=True,secure=bool(os.getenv("RENDER_EXTERNAL_HOSTNAME")) or request.url.scheme=="https",samesite="strict",max_age=28800)
        return dict(name=c.name.lower(),role=row[3])

@router.post("/logout")
def logout(request:Request,response:Response):
    with database() as db:db.execute("DELETE FROM sessions WHERE token=?",(token(request),))
    response.delete_cookie("ng3")
    return {"signed_out":True}

def admin():
    if principal.get()["role"]!="admin":raise HTTPException(403,"Administrator required")

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("role",choices=["admin","user"])
    args=parser.parse_args()
    with database() as db:
        if not db.execute("UPDATE users SET role=? WHERE name=?",(args.role,args.name.lower())).rowcount:
            raise SystemExit("Unknown account")
        db.execute("DELETE FROM sessions WHERE owner IN (SELECT id FROM users WHERE name=?)",(args.name.lower(),))
