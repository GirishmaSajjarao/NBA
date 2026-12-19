"""Version-scoped retrieval. Index objects live in the signed dataset checkpoint."""
import re,time,math,hashlib
from functools import lru_cache
from pathlib import Path
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .intelligence import sources

def tokens(t):return re.findall(r"\w+",t.casefold())
@lru_cache(maxsize=1)
def encoder():
    path=Path("storage/minilm")
    if not (path/"model.safetensors").exists():raise ValueError("MiniLM weights missing. Run download_model.py or select TF-IDF.")
    from sentence_transformers import SentenceTransformer
    import torch
    torch.set_num_threads(1)
    return SentenceTransformer(str(path.resolve()),device="cpu",local_files_only=True,trust_remote_code=False)

def index(items,semantic=False):
    if not items:return None
    texts=[t for _,t in items]
    v=TfidfVectorizer(ngram_range=(1,2),max_features=15000,sublinear_tf=True,token_pattern=r"(?u)\b\w+\b")
    from scipy.sparse import vstack
    v.fit(texts)
    matrix=vstack([v.transform(texts[i:i+256]) for i in range(0,len(texts),256)],format="csr")
    counts=[Counter(tokens(t)) for t in texts]
    df=Counter(k for c in counts for k in c)
    vectors=encoder().encode(texts,batch_size=16,normalize_embeddings=True) if semantic else None
    return dict(items=items,v=v,x=matrix,counts=counts,df=df,vectors=vectors)

def rebuild(s,semantic=False):
    items=[(f"{name} v{doc['version']} / {i+1}",t) for name,doc in s.get("documents",{}).items() for i,t in enumerate(doc["chunks"])]
    if len(items)>2000:raise ValueError("Limit documents to 2,000 passages")
    items+=sources(s)[:2000]
    s["index"]=index(items,semantic)

def retrieve(idx,q,method="hybrid",k=5,source="",rerank=False):
    if not idx or not tokens(q):return []
    n=len(idx["items"])
    mask=np.array([source.casefold() in name.casefold() for name,_ in idx["items"]])
    tf=cosine_similarity(idx["v"].transform([q]),idx["x"])[0]
    length=np.array([sum(c.values()) for c in idx["counts"]])
    norm=1.2*(.25+.75*length/max(1,length.mean()))
    bm=np.zeros(n)
    for term in set(tokens(q)):
        freq=np.array([c[term] for c in idx["counts"]])
        bm+=np.log((n+1)/(idx["df"][term]+.5))*freq*2.2/(freq+norm)
    scores={"tfidf":tf,"bm25":bm}
    if idx["vectors"] is not None and method in ("semantic","hybrid"):
        scores["semantic"]=idx["vectors"]@encoder().encode([q],normalize_embeddings=True)[0]
    if method!="hybrid" and method not in scores:raise ValueError("Build the MiniLM index first")
    fused=np.zeros(n)
    for key,a in scores.items():
        if method not in ("hybrid",key):continue
        valid=mask & (a>(.32 if key=="semantic" else 0))
        ids=np.argsort(-a)[valid[np.argsort(-a)]]
        fused[ids]+=1/(61+np.arange(len(ids))) if method=="hybrid" else a[ids]
    pool=[i for i in np.argsort(-fused) if fused[i]>0][:max(20,k)]
    if rerank:
        pool.sort(key=lambda i:len(set(tokens(q))&idx["counts"][i].keys()),reverse=True)
    return [dict(source=idx["items"][i][0],excerpt=idx["items"][i][1],score=float(fused[i]),
                 components={name:float(a[i]) for name,a in scores.items()}) for i in pool[:k]]

def grounded(hits):
    return "\n\n".join(f"[{h['source']}] {h['excerpt']}" for h in hits[:3]) or "Insufficient matching evidence."

CASES=[("a","Package arrived broken with damaged glass"),("b","Customer cannot access account after password reset"),("c","Payment charged twice on debit card"),("d","Parcel missing after shipment"),("e","Service restored after server restart"),("f","Duplicate billing on monthly subscription")]
QUESTIONS=[("damaged package",{"a"}),("billed twice",{"c","f"}),("cannot login",{"b"}),("delivery never arrived",{"d"}),("reboot fixed outage",{"e"})]
def benchmark(semantic=False,k=2):
    idx=index(CASES,semantic)
    report=[]
    for method in ["tfidf","bm25","hybrid"]+(["semantic"] if semantic else []):
        start=time.monotonic()
        metrics=[]
        for q,truth in QUESTIONS:
            hits=retrieve(idx,q,method,k)
            flags=[int(h["source"] in truth) for h in hits]
            gain=lambda a:sum(v/math.log2(i+2) for i,v in enumerate(a))
            metrics.append([sum(flags)/k,sum(flags)/len(truth),1/(flags.index(1)+1) if any(flags) else 0,int(any(flags)),gain(flags)/gain([1]*min(k,len(truth)))])
        report.append(dict(method=method,k=k,queries=len(metrics),ms=round((time.monotonic()-start)*1000,2),
             **dict(zip(["precision","recall","MRR","hit_rate","NDCG"],np.mean(metrics,axis=0).tolist()))))
    return report

def topics(idx):
    if not idx or len(idx["items"])<3:raise ValueError("Index three or more passages")
    from sklearn.cluster import KMeans
    from sklearn.neighbors import NearestNeighbors
    x=idx["vectors"] if idx["vectors"] is not None else idx["x"]
    labels=KMeans(n_clusters=min(5,len(idx["items"])),n_init=3,random_state=42).fit_predict(x)
    distances,ids=NearestNeighbors(n_neighbors=2,metric="cosine").fit(x).kneighbors(x)
    for i in range(len(ids)):
        if ids[i,1]==i:
            ids[i]=ids[i,::-1]
            distances[i]=distances[i,::-1]
    return [dict(source=idx["items"][i][0],cluster=int(label),nearest=idx["items"][ids[i,1]][0],similarity=float(1-distances[i,1]),
                 possible_duplicate=bool(distances[i,1]<.08)) for i,label in enumerate(labels[:300])]
