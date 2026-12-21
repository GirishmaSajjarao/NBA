"""Execute in an isolated demo vault. Explicit activation for synthetic data only."""
import os
os.environ.setdefault("NEXTGEN_HOME","storage/demo")
from pathlib import Path
import pandas as pd
from src.orchestrator import ingest,commit,save_records
from src.automl import train
from src.vault import save, restore
from src.recommendation_engine import recommend
from src.workflow import supervise,Mission,enrich
from src.rag import rebuild,retrieve
from src.utils import now
from src.intelligence import sensitivity,drift
from src.exporter import bundle
from io import BytesIO
from zipfile import ZipFile
from src.loader import load
import json

for file in sorted(Path("sample_data").glob("demo_*.csv")):
    s={}
    d=load(file.name,file.read_bytes())
    ingest(s,file.name,d)
    cfg=dict(target="outcome",objective="Classification",entity="entity_id",
        roles=dict(elapsed="numeric",severity="numeric",channel="category",remarks="text"))
    commit(s,"cfg",cfg)
    m=train(d,cfg,seconds=60)
    commit(s,"model",m)
    s["policy_config"]=dict(action="historical_action",outcome="outcome",desired="On time")
    s["policies"]=[dict(label="Delayed",name=name,step="Request operator approval",order=1,field=None)
                   for name in d.historical_action.dropna().unique()]
    x=m["pending"]
    rows=recommend(x,m,texts=["remarks"])
    enrich(m,x,rows)
    save_records(s,x,rows,d.loc[x.index])
    assert len(rows)==30 and all(r["requires_human_review"] for r in rows)
    assert any(r["alternatives"] for r in rows)
    assert len(sensitivity(m,x.head(1)))==4 and drift(m["reference"],x)
    rebuild(s)
    assert retrieve(s["index"],"reference check")
    assert all(r["similar_cases"] and r["supporting_keywords"] for r in rows)
    s["reviews"].append(dict(record_id=rows[0]["record_id"],workflow_id=rows[0]["workflow_id"],at=now(),status="Edit",action="Manual review",comment="Synthetic review example"))
    s["runs"]=[supervise(s,Mission(query="reference check"))]
    assert all(r["status"]=="complete" for r in s["runs"][0]["trace"])
    name=file.stem[5:].replace("_"," ").title()
    version=save(name,s)
    assert restore(name,version)["records"]==rows
    if rows:
        with ZipFile(BytesIO(bundle(s))) as z:
            assert not json.loads(z.read("manifest.json"))["errors"]
            assert z.read("report.pdf").startswith(b"%PDF")
    print(name,m["winner"],round(m["metrics"]["macro_F1"],4),len(rows),flush=True)
