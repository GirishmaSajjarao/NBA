import io, zipfile, time
import pandas as pd, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
from scipy.stats import ks_2samp
from .profiling import profile

def document(name, data, size=960, overlap=160):
    if not 100<=size<=3000 or not 0<=overlap<=size//2:raise ValueError("Overlap must be at most half the chunk size")
    if not 0 < len(data) <= 5_000_000:
        raise ValueError("Document limit is 5 MB")
    ext = name.lower().split(".")[-1]
    if ext == "txt":
        text = data.decode("utf-8-sig")
    elif ext == "pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted or len(reader.pages)>100:
            raise ValueError("Use an unencrypted PDF of at most 100 pages")
        text = "\n".join(p.extract_text() for p in reader.pages)
    elif ext == "docx":
        from docx import Document
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist())>25_000_000:
                raise ValueError("Expanded document too large")
        text = "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    else:
        raise ValueError("Unsupported document")
    if not text.strip() or len(text)>500000:
        raise ValueError("Provide selectable text under 500k characters")
    stride=size-overlap
    return [(f"{name} · chunk {i//stride+1}",text[i:i+size]) for i in range(0,len(text),stride)]

def sources(s):
    items = list(s.get("docs", []))
    for label, rule in s.get("rules",{}).items():
        items.append((f"Mapping {label}", " ".join(rule)))
    for c in s["profile"].index[s["profile"].role=="text"]:
        items.extend((f"{c} · index {i}",str(t)[:1200]) for i,t in s["raw"][c].dropna().head(3000).items())
    return items[:5000]

def search(items, query, k=5):
    if not items or not query.strip():
        return []
    try:
        v = TfidfVectorizer(ngram_range=(1,2),max_features=12000,sublinear_tf=True)
        x = v.fit_transform([t for _,t in items])
    except ValueError:
        return []
    q = v.transform([query[:1000]])
    scores = cosine_similarity(q,x)[0]
    if not q.nnz:
        return []
    if min(x.shape)>=8:
        lsa = TruncatedSVD(n_components=min(32,min(x.shape)//2),random_state=42)
        latent = lsa.fit_transform(x)
        scores = .65*scores + .35*cosine_similarity(lsa.transform(q),latent)[0]
    return [dict(source=items[i][0],excerpt=items[i][1],similarity=round(float(scores[i]),4))
            for i in np.argsort(-scores)[:k] if scores[i]>.08]

def drift(a,b):
    out=[]
    for c in a.columns.intersection(b.columns):
        x,y=a[c].dropna(),b[c].dropna()
        if min(len(x),len(y))<2:
            continue
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            d,p=ks_2samp(x,y)
            out.append(dict(field=c,test="KS",distance=d,p=p,inspect=bool(d>.1 and p<.05)))
        else:
            d=x.astype(str).value_counts(normalize=True).sub(y.astype(str).value_counts(normalize=True),fill_value=0).abs().sum()/2
            out.append(dict(field=c,test="TV",distance=d,inspect=bool(d>.2)))
    return out

def sensitivity(m,x):
    pipe=m["pipe"]
    variants=[x.copy()]
    for c in m["roles"]:
        z=x.copy()
        ref=m["reference"][c].dropna()
        if len(ref):
            z[c]=ref.median() if pd.api.types.is_numeric_dtype(ref) and m["roles"][c]=="numeric" else ref.mode().iloc[0]
        variants.append(z)
    frame=pd.concat(variants,ignore_index=True)
    pred=pipe.predict(frame)
    if hasattr(pipe,"predict_proba"):
        values=pipe.predict_proba(frame)[:,list(pipe.classes_).index(pred[0])]
    elif hasattr(pipe,"classes_"):
        values=(pred==pred[0]).astype(float)
    else:
        values=pred
    return pd.DataFrame([dict(field=c,reference=str(variants[i][c].iloc[0]),delta=float(values[0]-values[i]))
                         for i,c in enumerate(m["roles"],1)])

def answer(s,q):
    lower=q.lower()
    m=s.get("model")
    if "missing" in lower and "column" in lower:
        return str(s["raw"].isna().sum().nlargest(8).to_dict())+" [raw · null counts]"
    if "review" in lower:
        return str([r["record_id"] for r in s.get("records",[]) if r["requires_human_review"]][:50])+" [decision flags · first 50]"
    if m and "feature" in lower:
        return str(m["importance"])+" [model · global importance]"
    if m and "model" in lower:
        return f"{m['winner']} · {m['split']} · {m['warnings']} [validation and holdout]"
    for r in s.get("records",[]):
        if r["record_id"].lower() in lower.split():
            return r["rationale"]+" ["+r["record_id"]+"]"
    hits=search(sources(s),q,3)
    return "\n\n".join(f"[{h['source']}] {h['excerpt']}" for h in hits) or "Insufficient matching evidence."


def neighbors(m,x):
    ref=m["reference"].head(5000)
    prep=m["pipe"][0]
    scores=cosine_similarity(prep.transform(x),prep.transform(ref))[0]
    order=np.argsort(-scores)[:5]
    result=ref.iloc[order].copy()
    result["similarity_score"]=scores[order]
    if "training_labels" in m:
        result["observed_label"]=m["training_labels"].loc[result.index]
    return result
