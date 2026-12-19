"""Reproducible CPU benchmark. Run from the project root."""
import os,sys,json,time,subprocess,threading,csv
from pathlib import Path
from time import perf_counter as clock

def measure(n):
    import numpy as np,pandas as pd,psutil
    from src.orchestrator import ingest
    from src.automl import train
    from src.recommendation_engine import recommend
    from src.workflow import enrich
    from src.loader import load
    from src.cleaning import clean
    from sklearn.metrics.pairwise import cosine_similarity
    process=psutil.Process()
    peak=[process.memory_info().rss]
    def sample():
        while True:
            peak[0]=max(peak[0],process.memory_info().rss)
            time.sleep(.03)
    threading.Thread(target=sample,daemon=True).start()
    rng=np.random.default_rng(3100+n)
    wait=rng.integers(1,90,n)
    score=rng.random(n)
    y=np.where(score+wait/180+rng.normal(0,.16,n)>.8,"late","timely").astype(object)
    y[-n//10:]=None
    score[rng.random(n)<.05]=np.nan
    d=pd.DataFrame(dict(case_number=np.arange(n),elapsed=wait,severity=score,
        channel=rng.choice(["phone","portal","partner"],n),remarks=rng.choice(["Claim assessment needs coverage verification","Check coding for a historical discrepancy","Billing status is pending document review"],n),outcome=y))
    b=d.to_csv(index=False).encode()
    start=clock()
    s={}
    ingest(s,"scale.csv",load("scale.csv",b))
    clean(s["raw"],s["profile"].role.to_dict(),method="Median")
    ready=clock()
    cfg=dict(target="outcome",objective="Classification",roles={"elapsed":"numeric","severity":"numeric","channel":"category"})
    m=train(s["raw"],cfg,seconds=120)
    fitted=clock()
    x=m["pending"]
    runtimes=[]
    for _ in range(5):
        t=clock()
        m["pipe"].predict(x)
        runtimes.append((clock()-t)*1000)
    batch=clock()
    rows=recommend(x,m,force=True)
    enrich(m,x,rows)
    end=clock()
    assert len(rows)==n//10 and len(rows[-1]["similar_cases"])==3
    matrix=m["pipe"][0].transform(m["reference"].head(5000))
    sims=cosine_similarity(m["pipe"][0].transform(x.head(100)),matrix)
    t=clock()
    previous=np.array([np.argsort(-row)[:3] for row in sims])
    sort_ms=(clock()-t)*1000
    t=clock()
    from src.workflow import top_three
    current=np.array([top_three(row) for row in sims])
    select_ms=(clock()-t)*1000
    assert np.allclose(np.take_along_axis(sims,current,1),np.take_along_axis(sims,previous,1))
    return dict(rows=n,scored=len(x),processing_s=round(ready-start,4),training_s=round(fitted-ready,4),
        predict_batch_ms=round(float(np.median(runtimes)),3),predict_ms_per_row=round(float(np.median(runtimes))/len(x),6),
        decisions_with_neighbors_s=round(end-batch,4),total_s=round(end-start,4),peak_rss_MiB=round(peak[0]/2**20,2),
        winner=m["winner"],candidates=len(m["comparison"]),macro_F1=round(m["metrics"]["macro_F1"],5),
        full_sort_ms=round(sort_ms,3),partial_select_ms=round(select_ms,3))

if __name__=="__main__":
    if len(sys.argv)>1:print(json.dumps(measure(int(sys.argv[1]))))
    else:
        Path("evidence").mkdir(exist_ok=True)
        with open("evidence/performance.csv","w",newline="") as f:
            for n in [1000,10000,50000]:
                row=json.loads(subprocess.check_output([sys.executable,__file__,str(n)],env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1"),timeout=900))
                if n==1000:
                    writer=csv.DictWriter(f,fieldnames=row)
                    writer.writeheader()
                writer.writerow(row)
                f.flush()
                print(row,flush=True)
