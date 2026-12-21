import secrets,requests,sys,time
from pathlib import Path
base=sys.argv[1]
def check(r):
 print(r.request.path_url,r.status_code,flush=True)
 r.raise_for_status()
 return r
def account():
 c=requests.Session()
 data=dict(name="qa"+secrets.token_hex(6),password=secrets.token_urlsafe(24))
 for op in ("register","login"):check(c.post(base+"/auth/"+op,json=data,timeout=45))
 return c
check(requests.get(base+"/healthz",timeout=150))
assert requests.get(base+"/versions").status_code==401
c=account()
def post(path,**kwargs):return check(c.post(base+path,timeout=160,**kwargs))
file=Path("sample_data/demo_healthcare.csv")
q=dict(workspace="Upload")
q.update(post("/import",files={"file":(file.name,file.read_bytes())},data=q).json())
assert account().post(base+"/project",json=q).status_code==404
s=post("/project",json=q).json()
assert s["summary"] and s["correlation"]
q.update(post("/run",json=dict(q,op="clean",method="Median")).json())
assert post("/run",json=dict(q,op="nlp",text="remarks")).json()
q=post("/guided/start").json()
for stage in ["Cleaning","Language","AutoML","Activation","Retrieval","Agents","Policy and decisions","Explanation","Human review","Evaluation"]:
 print(stage,flush=True)
 q.update(post("/guided/step",json=dict(q,stage=stage,approved=True,review="Approve")).json())
s=post("/project",json=q).json()
assert len(s["demo"])==11 and s["qa"]
d=post("/dossier?index="+str(s["demo_row"]),json=q).json()
assert d["review"]["status"]=="Approve" and d["shap"] and d["history"] and d["policy"]
assert post("/plan",json=dict(q,goal=dict(question="Explain this recommendation"))).json()
for kind in ["pdf","xlsx","json","csv","zip"]:
 r=post("/report?kind="+kind,json=q)
 assert len(r.content)>50
 if kind=="pdf":assert r.content.startswith(b"%PDF")
q.update(post("/batch",data=q,files={"file":(file.name,file.read_bytes())}).json())
assert post("/project",json=q).json()["records"]
assert post("/run",json=dict(q,op="monitor")).json()["features"]
post("/auth/logout")
print("API complete")
