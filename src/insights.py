"""On-demand decision dossier assembled only from the selected revision."""
from . import rag,advanced

def policy_hits(s,r):
    if not s.get("documents"):return []
    items=[(f"{n} v{doc['version']} / {i+1}",text) for n,doc in s["documents"].items() for i,text in enumerate(doc["chunks"])]
    query=" ".join([r["recommended_action"],*r["supporting_keywords"]])[:500]
    return rag.retrieve(rag.index(items),query,k=3)

def dossier(s,i):
    r=s["records"][i]
    reviews=[a for a in s.get("reviews",[]) if a["record_id"]==r["record_id"] and a.get("workflow_id")==r["workflow_id"]]
    m=s.get("model")
    if m and r.get("model_version")!=m["version"]:raise ValueError("Choose the original model revision")
    cases=[]
    if m:
        for match in r.get("similar_cases",[]):
            index=match["index"]
            ref=m["reference"]
            labels=ref.index[ref.index.astype(str)==index]
            if len(labels):
                fields={c:str(v)[:280] for c,v in ref.loc[labels[0]].items() if c in s["profile"].index and not s["profile"].at[c,"sensitive"]}
                cases.append(dict(**match,features=fields))
    x=s["inputs"].iloc[[i]]
    current={c:str(v)[:350] if c not in s["profile"].index or not s["profile"].at[c,"sensitive"] else "Masked" for c,v in x.iloc[0].items()}
    return dict(record=dict(r,current_state=current),review=reviews[-1] if reviews else None,history=cases,
        policy=policy_hits(s,r),has_model=bool(m),workflow=r.get("workflow_id"),index=i,
        shap=s.get("demo_shap") if i==s.get("demo_row") and r.get("workflow_id")==s.get("demo_workflow") else None)
