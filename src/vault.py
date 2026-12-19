"""Private, single-user checkpoint store. Never accept uploaded artifacts."""
import hashlib, hmac, json, os, pickle, secrets, sqlite3, zlib
from pathlib import Path
from .utils import now

def connect():
    root = Path(os.getenv("NEXTGEN_HOME", "storage/v2"))
    from .access import principal,base
    if principal.get():root=base()/str(principal.get()["id"])
    root.mkdir(parents=True, exist_ok=True)
    path = root / "signing.key"
    if not path.exists():
        try:
            with path.open("xb") as f:
                f.write(secrets.token_bytes(32))
        except FileExistsError:
            pass
    if path.stat().st_size!=32:
        raise ValueError("Invalid workspace signing key")
    db = sqlite3.connect(root / "projects.db", timeout=8)
    db.execute("""CREATE TABLE IF NOT EXISTS versions(
        id INTEGER PRIMARY KEY, workspace TEXT, stamp TEXT, info TEXT,
        signature BLOB, payload BLOB)""")
    return db, path.read_bytes()

def catalog(workspace=None):
    db, _ = connect()
    with db:
        rows = db.execute("SELECT id,workspace,stamp,info,length(payload) FROM versions WHERE (? IS NULL OR workspace=?) ORDER BY id DESC",(workspace,workspace))
        return [dict(version=i,workspace=w,saved=t,bytes=n,**json.loads(j)) for i,w,t,j,n in rows]

def sign(key, workspace, data):
    return hmac.digest(key, workspace.encode()+b"\0"+data, "sha256")

def save(workspace, s):
    state = {k:v for k,v in s.items() if k not in ("snapshot","external","selected_record")}
    payload = zlib.compress(pickle.dumps(state, protocol=5), 2)
    m = state.get("model", {})
    info = dict(dataset=s.get("name"),dataset_id=s.get("dataset_id"),model=m.get("winner"),
                model_id=m.get("version"), metric=m.get("split",{}).get("metric"),
                test=m.get("metrics",{}).get("macro_F1",m.get("metrics",{}).get("MAE")),
                decisions=len(s.get("records",[])),reviews=len(s.get("reviews",[])))
    db,key = connect()
    with db:
        return db.execute("INSERT INTO versions VALUES(NULL,?,?,?,?,?)",
            (workspace,now(),json.dumps(info),sign(key,workspace,payload),payload)).lastrowid

def restore(workspace, version):
    db,key = connect()
    with db:
        row = db.execute("SELECT signature,payload FROM versions WHERE workspace=? AND id=?", (workspace,int(version))).fetchone()
    if not row or not hmac.compare_digest(row[0],sign(key,workspace,row[1])):
        raise ValueError("Missing checkpoint or invalid signature")
    return pickle.loads(zlib.decompress(row[1]))
