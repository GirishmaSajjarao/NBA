"""Account-scoped, resumable content manifest and disk-backed table store."""
import csv, hashlib, json, math, os, random, shutil, sqlite3, threading, time
from collections import Counter
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import pandas as pd
import psutil
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import access, vault
from .loader import detect
from .orchestrator import ingest
from .routes import Ref, pool, safe
from .batch_predict import batch

router=APIRouter(prefix="/tables", dependencies=[Depends(access.authorize)])
MiB=1024**2
CHUNK=4*MiB
SIZE=int(os.getenv("TABLE_MB",110))*MiB
ROWS=int(os.getenv("TABLE_ROWS",250000))
COLS=int(os.getenv("TABLE_COLUMNS",200))
HOST=bool(os.getenv("RENDER_EXTERNAL_HOSTNAME"))
SAMPLE=int(os.getenv("TABLE_SAMPLE",5000 if HOST else 25000))
lock=threading.RLock()
active={}
process=psutil.Process()

@router.get("/limits")
def limits():
    return dict(bytes=SIZE,rows=ROWS,columns=COLS,chunk=CHUNK,sample=SAMPLE,hosted=HOST)

def home():
    return access.base()/str(access.principal.get()["id"])/"tables"

def locate(key):
    if len(key)!=32 or not all(c in "0123456789abcdef" for c in key):
        raise HTTPException(404,"Unknown upload")
    path=home()/key
    if not (path/"meta").is_file():raise HTTPException(404,"Upload unavailable. Start again.")
    return path

def read(path):
    return json.loads((path/"meta").read_text(encoding="utf8"))

def save(path,**kw):
    with lock:
        m=read(path) if (path/"meta").exists() else {}
        m.update(kw)
        tmp=path/"meta.new"
        tmp.write_text(json.dumps(m,ensure_ascii=True),encoding="utf8")
        tmp.replace(path/"meta")
        return m

class Manifest(BaseModel):
    workspace:str=Field(min_length=1,max_length=60)
    filename:str=Field(min_length=1,max_length=180)
    size:int=Field(gt=0)
    hashes:list[str]=Field(min_length=1,max_length=512)
    sample:int=Field(default=2000,ge=100)
    sheet:int=Field(default=0,ge=0)

@router.post("/start")
def start(q:Manifest):
    if Path(q.filename).suffix.lower() not in (".csv",".xls",".xlsx",".json",".parquet"):
        raise ValueError("Choose CSV, XLS, XLSX, JSON or Parquet.")
    if q.size>SIZE:raise HTTPException(413,f"File exceeds {SIZE//MiB} MiB. Split it or use local processing.")
    if q.sample>SAMPLE:raise ValueError(f"Analysis sample exceeds {SAMPLE:,} rows.")
    if len(q.hashes)!=math.ceil(q.size/CHUNK) or any(len(h)!=64 or any(c not in "0123456789abcdef" for c in h) for h in q.hashes):
        raise ValueError("Invalid chunk manifest")
    with lock:
        root=home()
        root.mkdir(parents=True,exist_ok=True)
        pending=0
        for f in root.glob("*/meta"):
            m=read(f.parent)
            if f.parent not in active and m["state"]!="ready" and time.time()-f.stat().st_mtime>86400:
                shutil.rmtree(f.parent)
                continue
            if "manifest" not in m:continue
            if m["manifest"]==q.model_dump() and m["state"] not in ("ready","failed"):
                return status(f.parent.name)
            if m["state"]!="ready":pending+=1
        if pending>=5:raise HTTPException(429,"Finish or cancel outstanding uploads first.")
        if shutil.disk_usage(root).free<q.size*3+64*MiB:raise HTTPException(507,"Insufficient temporary disk space.")
        key=uuid4().hex
        path=root/key
        path.mkdir()
        return save(path,id=key,manifest=q.model_dump(),state="uploading",offset=0,rows=0)

@router.get("/{key}/status")
def status(key:str):
    with lock:
        path=locate(key)
        m=read(path)
        if m["state"] in ("queued","scanning","scoring","learning") and path not in active:
            m=save(path,state="paused")
        return m

@router.post("/{key}/part/{index}")
def part(key:str,index:int,file:UploadFile=File()):
    path=locate(key)
    data=file.file.read(CHUNK+1)
    with lock:
        m=read(path)
        q=m["manifest"]
        if "manifest" not in m or m["state"]!="uploading" or not 0<=index<len(q["hashes"]):raise HTTPException(409,"Invalid upload state.")
        if len(data)!=min(CHUNK,q["size"]-index*CHUNK) or hashlib.sha256(data).hexdigest()!=q["hashes"][index]:
            raise HTTPException(422,"Chunk size or SHA-256 mismatch. Retry the original file.")
        if index*CHUNK>m["offset"]:raise HTTPException(409,"Resume at the last confirmed byte.")
        if index*CHUNK==m["offset"]:
            with (path/"input").open("r+b" if (path/"input").exists() else "wb") as stream:
                stream.seek(m["offset"])
                stream.write(data)
                stream.truncate()
                stream.flush()
                os.fsync(stream.fileno())
            m=save(path,offset=m["offset"]+len(data))
        return {"offset":m["offset"]}

def records(path,q,meta):
    ext=Path(q["filename"]).suffix.lower()
    if ext==".csv":
        with path.open("rb") as f:
            import codecs
            prefix=f.read(65536)
            encoding="utf-16" if prefix.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"
            try:
                decoder=codecs.getincrementaldecoder(encoding)()
                decoder.decode(prefix)
                for block in iter(lambda:f.read(MiB),b""):decoder.decode(block)
                decoder.decode(b"",final=True)
            except UnicodeError:encoding="cp1252"
        first=codecs.getincrementaldecoder(encoding)().decode(prefix)
        if "\x00" in first:raise ValueError("Binary data in CSV. Export a UTF-8 table.")
        _,delimiter=detect(first.encode())
        meta.update(encoding=encoding,delimiter=delimiter)
        with path.open(encoding=encoding,newline="") as f:
            for row in csv.reader(f,delimiter=delimiter,strict=True):
                if row:yield row
    elif ext==".parquet":
        import pyarrow.parquet as pq
        with pq.ParquetFile(path) as f:
            if f.metadata.num_rows>ROWS or f.metadata.num_columns>COLS or any(field.type.num_fields for field in f.schema_arrow):
                raise ValueError(f"Use a flat Parquet file within {ROWS} rows and {COLS} columns.")
            if any(f.metadata.row_group(i).total_byte_size>180*MiB for i in range(f.metadata.num_row_groups)):
                raise ValueError("Parquet row group exceeds 180 MiB decoded. Export smaller row groups.")
            yield f.schema_arrow.names
            for block in f.iter_batches(batch_size=512,use_threads=False):
                yield from zip(*(col.to_pylist() for col in block.columns))
    elif ext==".json":
        import ijson
        with path.open("rb") as f:
            if not f.read(4096).lstrip().startswith(b"["):raise ValueError("Use a JSON array of flat records.")
            f.seek(0)
            names={}
            for item in ijson.items(f,"item"):
                if not isinstance(item,dict) or any(isinstance(v,(dict,list)) for v in item.values()):
                    raise ValueError("JSON must contain flat objects.")
                names.update(dict.fromkeys(item))
                if len(names)>COLS:raise ValueError(f"More than {COLS} JSON fields.")
            yield list(names)
            f.seek(0)
            for item in ijson.items(f,"item"):yield [item.get(c) for c in names]
    else:
        from contextlib import ExitStack
        with ExitStack() as stack:
            if ext==".xlsx":
                import openpyxl,zipfile
                with zipfile.ZipFile(path) as z:
                    if sum(i.file_size for i in z.infolist())>180*MiB or any("vbaproject" in i.lower() for i in z.namelist()):
                        raise ValueError("Workbook contains macros or exceeds 180 MiB expanded. Export CSV.")
                wb=openpyxl.load_workbook(stack.enter_context(path.open("rb")),read_only=True,data_only=True)
                stack.callback(wb.close)
                meta["sheets"]=wb.sheetnames
                ws=wb.worksheets[q["sheet"]]
                if (ws.max_column or 0)>COLS or (ws.max_row or 0)>ROWS+1:raise ValueError("Worksheet exceeds configured dimensions.")
                yield from ws.values
            else:
                import xlrd
                if path.stat().st_size>20*MiB:raise ValueError("Legacy XLS exceeds 20 MiB. Export CSV.")
                wb=xlrd.open_workbook(str(path),on_demand=True)
                stack.callback(wb.release_resources)
                meta["sheets"]=wb.sheet_names()
                ws=wb.sheet_by_index(q["sheet"])
                for i in range(ws.nrows):yield ws.row_values(i)

def decode(rows,cols):
    d=pd.DataFrame([json.loads(r[1]) for r in rows],columns=cols,index=[r[0] for r in rows])
    for c in cols:
        a=d[c].dropna()
        if not a.empty and not a.str.match(r"^0\d").any():
            n=pd.to_numeric(d[c],errors="coerce")
            if n.notna().sum()==len(a):d[c]=n
    return d

def monitor(stop,peak):
    if stop.is_set():raise InterruptedError()
    peak=max(peak,process.memory_info().rss)
    if HOST and peak>440*MiB:raise ValueError("Memory guard reached. Reduce the sample or run locally.")
    return peak

def scan(path,stop):
    start=time.monotonic()
    m=save(path,state="scanning",rows=0)
    q=m["manifest"]
    raw=path/"input"
    digest=hashlib.sha256()
    with raw.open("rb") as f:
        for expected in q["hashes"]:
            buf=f.read(CHUNK)
            if hashlib.sha256(buf).hexdigest()!=expected:raise ValueError("Stored bytes failed integrity validation.")
            digest.update(buf)
    del buf
    meta={}
    it=records(raw,q,meta)
    cols=[str(c or "").strip() for c in next(it,[])]
    if not 1<=len(cols)<=COLS or len(set(cols))!=len(cols) or any(not c or len(c)>200 for c in cols):
        raise ValueError(f"Provide 1 to {COLS} unique, nonempty headers of at most 200 characters.")
    missing=[0]*len(cols)
    count=peak=decoded=0
    dbfile=path/"rows.db"
    dbfile.unlink(missing_ok=True)
    with closing(sqlite3.connect(dbfile)) as db:
        db.executescript("""PRAGMA cache_size=-4096; PRAGMA temp_store=FILE;
            CREATE TABLE source(id INTEGER PRIMARY KEY,body TEXT);
            CREATE TABLE seen(d BLOB PRIMARY KEY) WITHOUT ROWID;""")
        for count,row in enumerate(it,1):
            if count>ROWS:raise ValueError(f"Dataset exceeds {ROWS:,} rows. Split it or increase TABLE_ROWS locally.")
            if len(row)!=len(cols):raise ValueError(f"Record {count:,} has {len(row)} fields. Expected {len(cols)}.")
            values=[]
            for i,x in enumerate(row):
                v=None if x is None or x=="" else str(x)
                if v is None:missing[i]+=1
                elif "\x00" in v:raise ValueError(f"Invalid null byte at record {count}.")
                values.append(v)
            body=json.dumps(values,ensure_ascii=False,separators=(",",":"))
            encoded=body.encode()
            decoded+=len(encoded)
            if len(encoded)>MiB or decoded>SIZE*4:raise ValueError("Decoded table exceeds safe row or expansion limits.")
            db.execute("INSERT INTO source VALUES(?,?)",(count,body))
            db.execute("INSERT OR IGNORE INTO seen VALUES(?)",(hashlib.sha256(encoded).digest(),))
            if count%2000==0:
                db.commit()
                peak=monitor(stop,peak)
                save(path,rows=count)
        if not count:raise ValueError("No data records found.")
        duplicates=count-db.execute("SELECT count(*) FROM seen").fetchone()[0]
        db.execute("DROP TABLE seen")
        db.commit()
        size=min(count,q["sample"],max(1,250000//len(cols)))
        ids=sorted(random.Random(42).sample(range(1,count+1),size))
        selected=[]
        used=0
        for i in ids:
            r=db.execute("SELECT id,body FROM source WHERE id=?",(i,)).fetchone()
            used+=len(r[1])
            if used>10*MiB:raise ValueError("Sample exceeds 10 MiB decoded. Choose fewer analysis rows.")
            selected.append(r)
        d=decode(selected,cols)
    peak=monitor(stop,peak)
    s={}
    ingest(s,q["filename"],d)
    from sklearn.feature_extraction.text import CountVectorizer
    text=[c for c in cols if s["profile"].at[c,"role"]=="text" and not s["profile"].at[c,"sensitive"]]
    if text:
        # Vocabulary learned on the declared sample, counts calculated on all rows.
        counts={}
        for c in text[:3]:
            vec=CountVectorizer(max_features=512,stop_words="english")
            try:vec.fit(d[c].fillna("").astype(str))
            except ValueError:continue
            counts[cols.index(c)]=(vec,0)
        with closing(sqlite3.connect(dbfile)) as db:
            cursor=db.execute("SELECT body FROM source")
            while counts and (chunk:=cursor.fetchmany(512)):
                peak=monitor(stop,peak)
                values=[json.loads(row[0]) for row in chunk]
                for j,(vec,n) in counts.items():
                    counts[j]=(vec,n+vec.transform([v[j] or "" for v in values]).sum(axis=0).A1)
        meta["term_counts"]={cols[j]:Counter(dict(zip(vec.get_feature_names_out(),map(int,n)))).most_common(12) for j,(vec,n) in counts.items()}
    def invalid(c):
        from .discovery import dates
        v=d[c].dropna()
        role=s["profile"].at[c,"role"]
        if role=="numeric":return int(pd.to_numeric(v,errors="coerce").isna().sum())
        if role in ("date","datetime"):return int(dates(v).isna().sum())
        return 0
    meta["sample_invalid"]={c:invalid(c) for c in cols}
    info=dict(id=path.name,local_worker=not HOST,total=count,analyzed=size,sampled=size if size<count else 0,
              columns=cols,missing=dict(zip(cols,missing)),duplicates=duplicates,sha256=digest.hexdigest(),
              masked=[c for c in cols if s["profile"].at[c,"sensitive"]],**meta)
    info.update(seconds=round(time.monotonic()-start,3),peak_mib=round(monitor(stop,peak)/MiB,1))
    s["source_table"]=info
    version=vault.save(q["workspace"],s)
    save(path,state="ready",rows=count,info=info,version=version)
    raw.unlink(missing_ok=True)

def run_task(path,stop,fn,args):
    try:fn(path,stop,*args)
    except InterruptedError:save(path,state="paused")
    except Exception as exc:
        reason=str(exc)[:200] if isinstance(exc,(ValueError,csv.Error)) and not isinstance(exc,UnicodeError) else "Could not process this table. Check format, worksheet and available storage."
        save(path,state="failed",error=reason)
        if fn==scan:
            for f in ["input","rows.db"]:(path/f).unlink(missing_ok=True)
    finally:
        with lock:active.pop(path,None)

def queue(path,fn,*args):
    import contextvars
    with lock:
        if path in active:return read(path)
        if len(active)>=6:raise HTTPException(429,"Processing queue full. Retry shortly.")
        stop=active[path]=threading.Event()
        m=save(path,state="queued")
        pool.submit(contextvars.copy_context().run,run_task,path,stop,fn,args)
        return m

@router.post("/{key}/finish")
def finish(key:str):
    with lock:
        path=locate(key)
        m=read(path)
        if "manifest" not in m:raise ValueError("Not a table upload.")
        if m["state"] in ("ready","failed"):return m
        if m["offset"]!=m["manifest"]["size"]:raise ValueError("Upload is incomplete.")
        return queue(path,scan)

@router.post("/{key}/cancel")
def cancel(key:str):
    with lock:
        path=locate(key)
        if path in active:active[path].set()
        elif read(path)["state"]=="uploading":shutil.rmtree(path)
        return {"cancelled":True}

@router.get("/{key}/preview")
def preview(key:str,page:int=0,search:str=""):
    path=locate(key)
    m=read(path)
    if "info" not in m or m["state"]!="ready" or not 0<=page<=ROWS or len(search)>100:raise ValueError("Invalid preview request.")
    info=m["info"]
    cols=info["columns"]
    with closing(sqlite3.connect(path/"rows.db")) as db:
        rows=[]
        skip=page*25 if search else 0
        for i,body in db.execute("SELECT * FROM source WHERE id>? ORDER BY id",(page*25 if not search else 0,)):
            r={c:("Masked" if c in info["masked"] else (v or "")[:250]) for c,v in zip(cols,json.loads(body))}
            if search and search.casefold() not in " ".join(r.values()).casefold():continue
            if skip:
                skip-=1
                continue
            rows.append(dict(source_row=i,values=r))
            if len(rows)>=25:break
        return rows

def score(path,stop,ref):
    from .policy import apply
    state=ref.read()
    model=state["model"]
    info=state["source_table"]
    target=model["config"]["target"]
    fields=info["columns"]
    start=time.monotonic()
    m=save(path,state="scoring")
    peak=m.get("peak_mib",0)*MiB
    with closing(sqlite3.connect(path/"queue.db")) as out, closing(sqlite3.connect(locate(info["id"])/"rows.db")) as db:
        out.executescript("""CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY,priority TEXT,body TEXT,review TEXT);
        CREATE TABLE IF NOT EXISTS checkpoint(id INTEGER PRIMARY KEY,scanned INTEGER);
        INSERT OR IGNORE INTO checkpoint VALUES(1,0);""")
        offset=out.execute("SELECT scanned FROM checkpoint").fetchone()[0]
        cursor=db.execute("SELECT id,body FROM source WHERE id>? ORDER BY id",(offset,))
        scored=out.execute("SELECT count(*) FROM results").fetchone()[0]
        while rows:=cursor.fetchmany(512):
            peak=monitor(stop,peak)
            subset=rows if m["all_rows"] else [r for r in rows if json.loads(r[1])[fields.index(target)] is None]
            if subset and model["config"].get("time"):
                from .discovery import dates
                j=fields.index(model["config"]["time"])
                times=dates(pd.Series([json.loads(r[1])[j] for r in subset]))
                cutoff=pd.Timestamp(model["split"]["last_train_label"])
                subset=[r for r,t in zip(subset,times) if pd.notna(t) and t>cutoff]
            if subset:
                frame=decode(subset,fields)
                x,recs,_=batch(model,frame,state.get("rules"),force=True)
                apply(state,frame,recs)
                for idx,r in zip(x.index,recs,strict=True):
                    out.execute("INSERT INTO results VALUES(?,?,?,NULL)",(int(idx),r["priority"],json.dumps(safe(r),default=str)))
                scored+=len(recs)
            offset=rows[-1][0]
            out.execute("UPDATE checkpoint SET scanned=?",(offset,))
            out.commit()
            save(path,rows=offset,scored=scored,peak_mib=round(peak/MiB,1))
    save(path,state="ready",seconds=round(time.monotonic()-start,3),scored=scored)

@router.post("/score")
def enqueue(q:Ref,all_rows:bool=False):
    s=q.read()
    model=s.get("model")
    if not model or not s.get("source_table"):raise ValueError("Activate a model on a stored table first.")
    if model["config"]["objective"]=="Next event":
        raise ValueError("Event windows cannot be split across chunks. Use whole entity histories in the standard workflow.")
    info=s["source_table"]
    key=hashlib.sha256(json.dumps([q.workspace,q.version,info["id"],all_rows]).encode()).hexdigest()[:32]
    path=home()/key
    with lock:
        path.mkdir(exist_ok=True)
        if (path/"meta").exists():
            if read(path)["state"]=="ready":return read(path)
        else:
            save(path,id=key,rows=0,scored=0,state="paused",all_rows=all_rows,source=info["id"],version=q.version,total=info["total"])
        return queue(path,score,q)

def results(key):
    path=locate(key)
    m=read(path)
    if "source" not in m or m["state"]!="ready":raise ValueError("Wait for a completed prediction job.")
    return path/"queue.db"

@router.get("/{key}/results")
def result_page(key:str,page:int=0,search:str="",priority:str=""):
    if not 0<=page<=ROWS or len(search)>100:raise ValueError("Invalid results query.")
    with closing(sqlite3.connect(results(key))) as db:
        records=db.execute("""SELECT id,body,review FROM results
          WHERE (?='' OR priority=?) AND (?='' OR instr(lower(body),lower(?))>0)
          ORDER BY priority='High' DESC,id LIMIT 25 OFFSET ?""",(priority,priority,search,search,25*page))
        return [dict(source_row=i,review=rev,**json.loads(body)) for i,body,rev in records]

@router.post("/{key}/review")
def review(key:str,row:int,decision:str):
    if decision not in ("Approve","Reject"):raise ValueError("Choose Approve or Reject.")
    with closing(sqlite3.connect(results(key))) as db,db:
        value=json.dumps(dict(by=access.principal.get()["id"],decision=decision,at=time.time()))
        if not db.execute("UPDATE results SET review=? WHERE id=?",(value,row)).rowcount:raise HTTPException(404,"Unknown prediction.")
    return {"review":value}

@router.get("/{key}/download")
def download(key:str):
    path=results(key)
    def stream():
        with closing(sqlite3.connect(path)) as db:
            for i,body,r in db.execute("SELECT id,body,review FROM results ORDER BY id"):
                yield json.dumps(dict(source_row=i,job=key,review=json.loads(r) if r else None,**json.loads(body)))+"\n"
    return StreamingResponse(stream(),media_type="application/x-ndjson",headers={"Content-Disposition":"attachment; filename=predictions.ndjson"})

def fit_local(path,stop,ref):
    """Local numeric classification only. Separate from the activated AutoML model."""
    import numpy as np
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import SGDClassifier
    from sklearn.metrics import confusion_matrix
    from .discovery import dates
    s=ref.read()
    info=s["source_table"]
    model=s["model"]
    cfg=model["config"]
    roles=model["roles"]
    target=cfg["target"]
    group=cfg.get("entity")
    stamp=cfg.get("time")
    scaler=StandardScaler()
    estimator=SGDClassifier(loss="log_loss",random_state=42)
    source=locate(info["id"])/"rows.db"
    classes=set()
    totals=Counter()
    peak=0
    t=time.monotonic()
    last=None
    with closing(sqlite3.connect(source)) as db:
        for phase in ("scale","fit","evaluate"):
            save(path,state="learning",phase=phase,rows=0)
            cursor=db.execute("SELECT id,body FROM source ORDER BY id")
            if phase=="fit":
                labels=sorted(classes)
                if not 2<=len(labels)<=80:raise ValueError("Need 2-80 observed training classes.")
                matrices={k:np.zeros((len(labels),len(labels)),dtype=int) for k in ["validation","test"]}
            if phase=="evaluate":
                results_db=path/"queue.db"
                results_db.unlink(missing_ok=True)
                with closing(sqlite3.connect(results_db)) as out:
                    out.execute("CREATE TABLE results(id INTEGER PRIMARY KEY,priority TEXT,body TEXT,review TEXT)")
            while rows:=cursor.fetchmany(1024):
                peak=monitor(stop,peak)
                frame=pd.DataFrame([json.loads(r[1]) for r in rows],columns=info["columns"],index=[r[0] for r in rows])
                y=frame[target]
                if stamp:
                    dt=dates(frame[stamp])
                    if dt.isna().any():raise ValueError("Invalid timestamps in source.")
                    cutoff=pd.Timestamp(model["split"]["last_train_label"])
                    valid_start=pd.Timestamp(model["split"]["first_test"])
                    train=dt<=cutoff
                    after=dt>=valid_start
                    # Keep the original chronological boundary; split the later period by time.
                    if phase=="scale":last=max(last or dt.max(),dt.max())
                    valid=after & (dt<valid_start+(last-valid_start)/2)
                    test=after & ~valid
                else:
                    if group and frame[group].isna().any():raise ValueError("Missing split keys in source.")
                    keys=frame[group] if group else frame.index.to_series()
                    bucket=keys.map(lambda x:int(hashlib.sha256(str(x).encode()).hexdigest()[:8],16)%10)
                    train,valid,test=bucket<7,(bucket>=7)&(bucket<9),bucket==9
                x=frame[list(roles)].apply(pd.to_numeric,errors="coerce")
                if not np.isfinite(x.to_numpy(dtype=float)).all():raise ValueError("Local incremental training requires complete finite numeric predictors.")
                take=train & y.notna()
                if phase=="scale":
                    if take.any():
                        scaler.partial_fit(x.loc[take])
                        classes.update(y.loc[take])
                        if len(classes)>80:raise ValueError("More than 80 training classes.")
                        totals["train"]+=int(take.sum())
                elif phase=="fit":
                    if take.any():estimator.partial_fit(scaler.transform(x.loc[take]),y.loc[take].astype(str),classes=labels)
                else:
                    for k,mask in (("validation",valid),("test",test)):
                        selected=mask & y.notna()
                        if not selected.any():continue
                        obs=y.loc[selected]
                        if not set(obs)<=classes:raise ValueError("Unseen class in held-out rows.")
                        pred=estimator.predict(scaler.transform(x.loc[selected]))
                        matrices[k]+=confusion_matrix(obs,pred,labels=labels)
                        totals[k]+=int(selected.sum())
                    eligible=y.isna()
                    if stamp:eligible &= dt>cutoff
                    if eligible.any():
                        pending=x.loc[eligible]
                        probs=estimator.predict_proba(scaler.transform(pending))
                        with closing(sqlite3.connect(results_db)) as out,out:
                            for i,p in zip(pending.index,probs):
                                label=labels[int(p.argmax())]
                                r=dict(record_id=f"local-{i}",ml_predicted_action=label,ml_confidence=float(p.max()),recommended_action="Review forecast",rationale="Local incremental logistic forecast. No intervention policy applied.",requires_human_review=True)
                                out.execute("INSERT INTO results VALUES(?,?,?,NULL)",(int(i),"Normal",json.dumps(r)))
                                totals["predictions"]+=1
                save(path,rows=rows[-1][0],scored=totals["predictions"],peak_mib=round(peak/MiB,1))
    if not totals["validation"] or not totals["test"]:raise ValueError("Insufficient independent validation or test records.")
    metrics={k:float(np.trace(mat)/mat.sum()) for k,mat in matrices.items()}
    save(path,state="ready",counts=dict(totals),accuracy=metrics,seconds=round(time.monotonic()-t,2))

@router.post("/local")
def local(q:Ref):
    if HOST:raise HTTPException(403,"Open the native installation to run the local worker.")
    s=q.read()
    model=s.get("model")
    if not model or not s.get("source_table"):raise ValueError("Activate a numeric classifier on a stored table.")
    cfg=model["config"]
    if cfg["objective"]!="Classification" or set(model["roles"].values())!={"numeric"}:
        raise ValueError("Choose a classification model with only numeric predictors.")
    if cfg.get("entity") and cfg.get("time"):raise ValueError("Use a single grouping or chronological split key.")
    info=s["source_table"]
    key=hashlib.sha256(json.dumps(["local",q.workspace,q.version,info["id"]]).encode()).hexdigest()[:32]
    path=home()/key
    with lock:
        path.mkdir(exist_ok=True)
        if (path/"meta").exists() and read(path)["state"]=="ready":return read(path)
        if path not in active:
            save(path,id=key,rows=0,scored=0,state="paused",source=info["id"],version=q.version,total=info["total"])
        return queue(path,fit_local,q)
