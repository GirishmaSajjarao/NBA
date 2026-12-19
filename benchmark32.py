"""Generate only synthetic records and exercise the same public HTTP protocol as React."""
import csv,hashlib,json,sys,secrets,tempfile,time,requests
from pathlib import Path
from datetime import datetime,timedelta

def generate(path,n):
    base=datetime(2021,1,1)
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.writer(f)
        w.writerow("row_id entity timestamp units amount channel region phase service duration rating remarks channel_code outcome".split())
        for i in range(n):
            text="Synthetic service review pending account documentation and routing for regional operations team"
            if n>=250000:text+=" automated verification of routing and support details"*5
            w.writerow([i+1,i//4,base+timedelta(minutes=i),i%91,(i*37)%1379,("desk","web","phone")[i%3],
                        i%11,i%7,"standard",i%391,i%5,text+" "+str(i%97),i%3,
                        "" if i%10==0 else ("Late" if (i%91+i%7)>50 else "Ready")])

def benchmark(base,ns):
    c=requests.Session()
    creds=dict(name="scale"+secrets.token_hex(6),password=secrets.token_urlsafe(24))
    def call(path,payload=None,**kw):
        for k in range(4):
            try:
                r=c.request("POST" if payload is not None or kw else "GET",base+path,json=payload,timeout=150,**kw)
                if r.status_code<500 and r.status_code!=429:break
            except requests.RequestException:
                if k==3:raise
            time.sleep(2**k)
        if not r.ok:raise RuntimeError(path,r.status_code,r.text[:230])
        return r.json()
    for op in ["register","login"]:call("/auth/"+op,creds)
    size=call("/tables/limits")["chunk"]
    def poll(key):
        for i in range(900):
            m=call("/tables/"+key+"/status")
            if m["state"]=="ready":return m
            if m["state"] in ["failed","paused"]:raise RuntimeError(m.get("error","paused"))
            time.sleep(2 if base.startswith("https") else .45)
        raise TimeoutError()
    for n in ns:
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"synthetic.csv"
            generate(path,n)
            start=time.monotonic()
            hashes=[]
            digest=hashlib.sha256()
            with path.open("rb") as f:
                for b in iter(lambda:f.read(size),b""):
                    hashes.append(hashlib.sha256(b).hexdigest())
                    digest.update(b)
            args=dict(filename=path.name,size=path.stat().st_size,workspace="Scale"+str(n),hashes=hashes,sample=1000)
            m=call("/tables/start",args)
            key=m["id"]
            prefix="/tables/"+key
            with path.open("rb") as f:
                for i in range(len(hashes)):
                    b=f.read(size)
                    if i==1:assert call("/tables/start",args)["offset"]==size
                    assert call(prefix+"/part/"+str(i),files=dict(file=("part",b)))["offset"]==f.tell()
            info=dict(rows=n,bytes=path.stat().st_size,upload_s=round(time.monotonic()-start,3))
            print("Uploaded",info,flush=True)
            call(prefix+"/finish",{})
            m=poll(key)
            a=m["info"]
            assert a["total"]==n and a["sha256"]==digest.hexdigest() and a["duplicates"]==0 and len(a["columns"])==14
            assert a["missing"]["outcome"]==(n+9)//10
            assert call(prefix+"/preview?page="+str((n-1)//25))[-1]["source_row"]==n
            info.update(scan_s=a["seconds"],rss_mib=a["peak_mib"],sample=a["analyzed"])
            print("Scanned",info,flush=True)
            q=dict(workspace=args["workspace"],version=m["version"])
            if n==170189:
                def run(op,**args):
                    return call("/run",dict(q,op=op,**args))
                view=call("/project",q)
                assert view["summary"] and view["correlation"]
                q.update(run("clean",method="Median"))
                assert run("nlp",text="remarks")
                q.update(run("index"))
                assert run("search",text="routing documentation",method="hybrid")["hits"]
                q.update(run("agents",text="routing"))
            start=time.monotonic()
            job=call("/train",dict(q,objective=dict(target="outcome",features=["units","amount","channel"],objective="Classification",trials=1,families=["linear"]),approved=True))
            for _ in range(300):
                j=call("/job/"+job["id"],{})
                if j["state"] not in ["queued","running"]:break
                time.sleep(1)
            assert j["state"]=="ready",j
            q["version"]=j["version"]
            q.update(call("/run",dict(q,op="activate",approved=True)))
            info.update(train_s=round(time.monotonic()-start,3))
            if n==170189:
                q.update(run("decide",approved=True))
                assert run("shap")["local"]
                q.update(run("review",method="Approve",text="Synthetic review"))
                q.update(run("evaluate"))
                assert c.post(base+"/report?kind=pdf",json=q,timeout=120).content.startswith(b"%PDF")
                print("Large source analysis, retrieval, agents, SHAP, review and report passed",flush=True)
            job=call("/tables/score",q)
            scored=poll(job["id"])
            assert scored["scored"]==(n+9)//10 and scored["rows"]==n,scored
            result="/tables/"+job["id"]
            row=call(result+"/results")[0]
            assert (row["source_row"]-1)%10==0
            assert call(result+"/review?decision=Approve&row="+str(row["source_row"]),{})["review"]
            info.update(predictions=scored["scored"],batch_s=scored["seconds"],batch_rss_mib=scored["peak_mib"])
            print("RESULT",json.dumps(info),flush=True)
    call("/auth/logout",{})

if __name__=="__main__":
    ns=list(map(int,sys.argv[2:])) or [1000,5000,10000,50000,100000,170189,250000]
    if sys.argv[1]=="local":
        sys.path.insert(0,str(Path(__file__).parent/"tests"))
        from test_restart import server
        with tempfile.TemporaryDirectory() as root,server(root) as url:benchmark(url,ns)
    else:benchmark(sys.argv[1],ns)
