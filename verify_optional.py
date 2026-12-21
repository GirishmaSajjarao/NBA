from pathlib import Path
import json
from src.loader import load
from src.automl import train
from src.advanced import tune
from sklearn.model_selection import StratifiedKFold
from importlib.metadata import version
import numpy as np

def check():
    d=load("sample.csv",Path("sample_data/A_classification.csv").read_bytes()).dropna(subset=["outcome"])
    roles={"signal":"numeric","zone":"category"}
    data=d[list(roles)].iloc[:100]
    y=d.outcome.iloc[:100]
    results={}
    for family in ("xgboost","lightgbm","catboost"):
        cfg=dict(families=[family],trials=1,trees=30)
        pipe,trials=tune(data,y,list(StratifiedKFold(3,shuffle=True,random_state=42).split(data,y)),roles,cfg,False,90,lambda:False)
        assert pipe is not None and trials[0]["state"]=="COMPLETE"
        pipe.fit(data,y)
        probabilities=pipe.predict_proba(data.iloc[:4])
        assert np.allclose(probabilities.sum(axis=1),1)
        results[family]=dict(version=version(family),folds=trials[0]["folds"],predictions=len(probabilities))
        print(family,results[family],flush=True)
    import spacy
    nlp=spacy.load("en_core_web_sm",disable=["parser","lemmatizer"])
    doc=nlp("Microsoft opened an office in London on Monday.")
    entities={e.text:e.label_ for e in doc.ents}
    assert entities.get("London")=="GPE" and entities.get("Microsoft")=="ORG"
    results["spacy"]=dict(version=spacy.__version__,model=nlp.meta["version"],entities=entities)
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/optional.json").write_text(json.dumps(results,indent=2))
    print(results["spacy"])

if __name__=="__main__":check()
