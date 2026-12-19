"""Same-origin sessions. Account IDs, never caller-supplied paths, select the vault."""
import hashlib,hmac,os,secrets,sqlite3,time
from pathlib import Path
from contextvars import ContextVar
from fastapi import APIRouter,Request,Response,HTTPException
from pydantic import BaseModel,Field,SecretStr
from collections import defaultdict,deque
from threading import Lock
import re, ssl, smtplib
from email.message import EmailMessage
from email_validator import validate_email, EmailNotValidError
from fastapi import Depends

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
    if db.execute("PRAGMA user_version").fetchone()[0]<1:
        with db:
            db.execute("BEGIN IMMEDIATE")
            columns={r[1] for r in db.execute("PRAGMA table_info(users)")}
            for col,kind in (("full_name","TEXT"),("email","TEXT"),("verified","INTEGER NOT NULL DEFAULT 0")):
                if col not in columns:
                    db.execute(f"ALTER TABLE users ADD COLUMN {col} {kind}")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS email_unique ON users(email COLLATE NOCASE)")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS username_unique ON users(name COLLATE NOCASE)")
            db.execute("CREATE TABLE IF NOT EXISTS verification(owner INTEGER PRIMARY KEY, digest TEXT, expires REAL, attempts INTEGER)")
            db.execute("PRAGMA user_version=1")
    return db

def limit(key,n):
    with lock:
        now=time.monotonic()
        if len(rates)>=2048 and key not in rates:
            for old in [k for k,v in rates.items() if not v or v[-1]<now-60]:
                del rates[old]
        q=rates[key]
        while q and q[0]<now-60:q.popleft()
        if len(q)>=n:raise HTTPException(429,"Rate limit reached. Retry in a minute.")
        q.append(now)

def digest(password,salt):
    return hashlib.scrypt(password.encode(),salt=salt,n=32768,r=8,p=2,maxmem=128*1024**2)

def token(request):
    return hashlib.sha256(request.cookies.get("ng3","").encode()).hexdigest()

async def authorize(request:Request):
    with database() as db:
        row=db.execute("SELECT id,name,role,full_name,email,verified FROM users JOIN sessions ON owner=id WHERE token=? AND expires>?",(token(request),time.time())).fetchone()
    if not row:raise HTTPException(401,"Sign in to continue")
    limit(("user",row[0]),360)
    request.state.owner=row[0]
    key=principal.set(profile(row))
    try:yield
    finally:principal.reset(key)

def profile(row):
    return dict(id=row[0],name=row[1],role=row[2],full_name=row[3],email=row[4],
                email_verified=bool(row[5]),verification_available=mail_ready())

def mail_ready():
    return bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_FROM"))

def email_address(value):
    try:
        return validate_email(value.strip(),check_deliverability=False,allow_smtputf8=False).ascii_email.lower()
    except EmailNotValidError:
        raise HTTPException(422,"Enter a valid email address.") from None

class Credentials(BaseModel):
    name:str
    password:SecretStr

class Registration(Credentials):
    full_name:str|None=None
    email:str|None=None
    confirm_password:SecretStr|None=None

def identifier(value):
    value=value.strip()
    if "@" in value:return email_address(value)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,48}",value):
        raise HTTPException(422,"Use 3-48 letters, numbers, dots, underscores or hyphens for your username.")
    return value.lower()

@router.post("/register")
def register(c:Registration,request:Request):
    limit(("register",request.client.host),12)
    name=identifier(c.name)
    password=c.password.get_secret_value()
    if not 12<=len(password)<=128 or not password.strip():
        raise HTTPException(422,"Use a password of 12 to 128 characters.")
    full=email=None
    # Preserve the original two-field integration contract.
    if c.model_fields_set & {"full_name","email","confirm_password"}:
        full=" ".join((c.full_name or "").split())
        if not 2<=len(full)<=100 or not any(ch.isalpha() for ch in full) or not full.isprintable():
            raise HTTPException(422,"Enter your full name (2-100 characters).")
        email=email_address(c.email or "")
        if "@" in name:
            raise HTTPException(422,"Choose a username separate from your email address.")
        if not c.confirm_password or password!=c.confirm_password.get_secret_value():
            raise HTTPException(422,"Passwords do not match.")
    elif "@" in name:
        email=name
        name="member-"+secrets.token_hex(8)
    salt=secrets.token_bytes(16)
    try:
        with database() as db:
            db.execute("INSERT INTO users(name,salt,digest,role,full_name,email) VALUES(?,?,?,'user',?,?)",
                       (name,salt,digest(password,salt),full,email))
    except sqlite3.IntegrityError:
        raise HTTPException(409,"Username or email is already registered. Sign in or use different details.") from None
    return {"registered":True,"name":name,"email_verified":False}

@router.post("/login")
def login(c:Credentials,request:Request,response:Response):
    limit(("login",request.client.host),20)
    account=identifier(c.name)
    limit(("account",hashlib.sha256(account.encode()).digest()),8)
    with database() as db:
        row=db.execute("SELECT id,name,role,full_name,email,verified,salt,digest FROM users WHERE name=? COLLATE NOCASE OR email=? COLLATE NOCASE",(account,account)).fetchone()
        password=c.password.get_secret_value()
        if not 12<=len(password)<=128:raise HTTPException(401,"Incorrect username, email or password.")
        check=digest(password,row[6] if row else bytes(16))
        if not row or not hmac.compare_digest(check,row[7]):
            raise HTTPException(401,"Incorrect username, email or password.")
        raw=secrets.token_urlsafe(32)
        db.execute("DELETE FROM sessions WHERE expires<=? OR token=?",(time.time(),token(request)))
        db.execute("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(raw.encode()).hexdigest(),row[0],time.time()+28800))
        request.state.owner=row[0]
        response.set_cookie("ng3",raw,httponly=True,secure=bool(os.getenv("RENDER_EXTERNAL_HOSTNAME")) or request.url.scheme=="https",samesite="strict",max_age=28800)
        return profile(row)

@router.post("/send-code",dependencies=[Depends(authorize)])
def send_code():
    user=principal.get()
    if not user["email"] or user["email_verified"] or not mail_ready():
        raise HTTPException(409,"Email verification is unavailable.")
    limit(("mail",user["id"]),1)
    code=f"{secrets.randbelow(1000000):06d}"
    nonce=secrets.token_hex(16)
    with database() as db:
        db.execute("INSERT OR REPLACE INTO verification VALUES(?,?,?,0)",
                   (user["id"],nonce+hashlib.sha256((nonce+code).encode()).hexdigest(),time.time()+600))
    try:
        message=EmailMessage()
        message["From"]=os.environ["SMTP_FROM"]
        message["To"]=user["email"]
        message["Subject"]="Verify your NEXTGEN AI email"
        message.set_content(f"Enter {code} in NEXTGEN AI within 10 minutes. Do not share this code.")
        with smtplib.SMTP(os.environ["SMTP_HOST"],int(os.getenv("SMTP_PORT","587")),timeout=8) as mail:
            mail.starttls(context=ssl.create_default_context())
            if os.getenv("SMTP_USER"):mail.login(os.environ["SMTP_USER"],os.getenv("SMTP_PASSWORD",""))
            mail.send_message(message)
    except (OSError,ValueError,smtplib.SMTPException):
        raise HTTPException(503,"Email delivery failed. You can keep using your account.") from None
    return {"sent":True}

class Code(BaseModel):
    code:SecretStr

@router.post("/verify",dependencies=[Depends(authorize)])
def verify(c:Code):
    owner=principal.get()["id"]
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT digest FROM verification WHERE owner=? AND expires>? AND attempts<5",(owner,time.time())).fetchone()
        if row:
            nonce=row[0][:32]
            if hmac.compare_digest(row[0][32:],hashlib.sha256((nonce+c.code.get_secret_value()).encode()).hexdigest()):
                db.execute("UPDATE users SET verified=1 WHERE id=?",(owner,))
                db.execute("DELETE FROM verification WHERE owner=?",(owner,))
                return {"email_verified":True}
            db.execute("UPDATE verification SET attempts=attempts+1 WHERE owner=?",(owner,))
    raise HTTPException(422,"Invalid or expired code. Request a new code if needed.")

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
