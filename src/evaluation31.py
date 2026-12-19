"""Frozen relevance judgments, separate from the production retrieval index."""
from pathlib import Path
from time import perf_counter
import json,math,hashlib
import numpy as np
from pydantic import BaseModel,ConfigDict
from . import rag

class Citation(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    source:str
    excerpt:str
    score:float
    components:dict[str,float]

def read(name):
    return [tuple(line.split("\t")) for line in Path("evaluation",name+".tsv").read_text(encoding="utf8").splitlines()]

def evaluate(semantic=False,k=3,details=None):
    docs=read("corpus")
    by_id=dict(docs)
    idx=rag.index(docs,semantic)
    questions=read("gold")
    assert len(set(q for q,_ in questions))==len(questions)>=100
    assert len(by_id)==len(docs) and all(truth in by_id and q.casefold() not in [t.casefold() for t in by_id.values()] for q,truth in questions)
    results=[]
    for method in ["tfidf","bm25"]+(["semantic"] if semantic else [])+["hybrid"]:
        rows=[]
        for q,truth in questions:
            start=perf_counter()
            hits=rag.retrieve(idx,q,method,k)
            ms=1000*(perf_counter()-start)
            ids=[h["source"] for h in hits]
            rank=ids.index(truth)+1 if truth in ids else 0
            text=rag.grounded(hits[:1])
            grounded=bool(hits) and text==f"[{ids[0]}] {by_id[ids[0]]}"
            valid=True
            try:
                for h in hits:Citation.model_validate_json(json.dumps(h,allow_nan=False))
            except ValueError:valid=False
            rows.append(dict(method=method,query=q,gold=truth,returned=ids,latency_ms=ms,
                precision=int(rank>0)/k,recall=int(rank>0),MRR=1/rank if rank else 0,
                NDCG=1/math.log2(1+rank) if rank else 0,hit_rate=int(rank>0),citation_accuracy=int(rank==1),
                answered=int(bool(hits)),grounded=int(grounded),valid=int(valid)))
        if details is not None:details.extend(rows)
        a=sum(r["answered"] for r in rows)
        latency=[r["latency_ms"] for r in rows]
        results.append(dict(method=method,k=k,queries=len(rows),answered=a,
            p50_ms=round(float(np.median(latency)),3),p95_ms=round(float(np.percentile(latency,95)),3),
            **{key:round(float(np.mean([r[key] for r in rows])),5) for key in ["precision","recall","MRR","NDCG","hit_rate","citation_accuracy"]},
            exact_grounding=round(sum(r["grounded"] for r in rows)/a,5) if a else None,
            valid_output=round(sum(r["valid"] for r in rows if r["answered"])/a,5) if a else None))
    return results

if __name__=="__main__":
    details=[]
    scores=evaluate(True,details=details)
    out=Path("evidence")
    out.mkdir(exist_ok=True)
    report=dict(inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path("evaluation").glob("*.tsv")},metrics=scores,cases=details)
    (out/"retrieval.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(scores)
