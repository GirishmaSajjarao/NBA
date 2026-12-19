import time,os
import numpy as np,pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error,f1_score
from sklearn.pipeline import make_pipeline
from .feature_engineering import preprocessing

def tune(xt,yt,folds,roles,cfg,reg,seconds,stop):
    import optuna
    from sklearn.ensemble import RandomForestClassifier,RandomForestRegressor,ExtraTreesClassifier,ExtraTreesRegressor,GradientBoostingClassifier,GradientBoostingRegressor
    from sklearn.linear_model import LogisticRegression,Ridge
    from sklearn.svm import LinearSVC,LinearSVR
    from sklearn.preprocessing import FunctionTransformer
    from .automl import dense
    families=cfg.get("families") or ["linear","forest","extra","svm"]
    study=optuna.create_study(direction="minimize" if reg else "maximize",
        sampler=optuna.samplers.TPESampler(seed=42,n_startup_trials=3),
        pruner=optuna.pruners.MedianPruner(n_startup_trials=3))
    def build(t):
        family=t.suggest_categorical("family",families)
        transform="passthrough"
        if family in ("linear","svm"):
            c=t.suggest_float("regularization",.01,20,log=True)
            if family=="svm":
                model=(LinearSVR if reg else LinearSVC)(C=c,random_state=42)
            else:
                model=Ridge(alpha=c,solver="lsqr") if reg else LogisticRegression(C=c,max_iter=700,class_weight="balanced")
        else:
            n=t.suggest_int("trees",30,cfg.get("trees",100),step=10)
            depth=t.suggest_int("depth",2,10)
            kw=dict(n_estimators=n,max_depth=depth,random_state=42)
            if family=="forest":model=(RandomForestRegressor if reg else RandomForestClassifier)(**kw,n_jobs=1)
            elif family=="extra":model=(ExtraTreesRegressor if reg else ExtraTreesClassifier)(**kw,n_jobs=1)
            elif family=="gradient":
                model=(GradientBoostingRegressor if reg else GradientBoostingClassifier)(**kw,n_iter_no_change=None if cfg.get("time") or cfg.get("entity") else 6)
                transform=FunctionTransformer(dense)
            elif family=="xgboost":
                import xgboost as xgb
                model=(xgb.XGBRegressor if reg else xgb.XGBClassifier)(**kw,n_jobs=1)
                if not reg:model=EncodedXGB(model)
            elif family=="lightgbm":
                import lightgbm as lgb
                model=(lgb.LGBMRegressor if reg else lgb.LGBMClassifier)(**kw,n_jobs=1,verbosity=-1)
            elif family=="catboost":
                import catboost as cb
                model=(cb.CatBoostRegressor if reg else cb.CatBoostClassifier)(**kw,thread_count=1,verbose=False,allow_writing_files=False)
            else:raise ValueError("Unsupported family")
        return make_pipeline(preprocessing(roles,cfg.get("bins",False),cfg.get("frequency",False)),transform,model)
    def run(t):
        pipe=build(t)
        scores=[]
        for j,(a,b) in enumerate(folds):
            if stop():raise InterruptedError("Training cancelled or memory budget exceeded")
            pred=clone(pipe).fit(xt.iloc[a],yt.iloc[a]).predict(xt.iloc[b])
            scores.append(float(mean_absolute_error(yt.iloc[b],pred) if reg else f1_score(yt.iloc[b],pred,average="macro")))
            t.report(np.mean(scores),j)
            t.set_user_attr("folds",scores.copy())
            if t.should_prune():raise optuna.TrialPruned()
        return np.mean(scores)
    study.optimize(run,n_trials=min(cfg["trials"],30),timeout=max(1,seconds),catch=(ValueError,ImportError))
    trials=[dict(number=t.number,state=t.state.name,params=t.params,value=t.value,folds=t.user_attrs.get("folds",[]),seconds=t.duration.total_seconds()) for t in study.trials]
    if not any(t["state"]=="COMPLETE" for t in trials):return None,trials
    best=study.best_trial
    return build(optuna.trial.FixedTrial(best.params)),trials

from sklearn.base import BaseEstimator,ClassifierMixin
class EncodedXGB(ClassifierMixin,BaseEstimator):
    def __init__(self,model):self.model=model
    def fit(self,x,y):
        self.classes_,labels=np.unique(y,return_inverse=True)
        self.model.fit(x,labels)
        return self
    def predict(self,x):return self.classes_[self.model.predict(x).astype(int)]
    def predict_proba(self,x):return self.model.predict_proba(x)

def explain(m,x):
    """Permutation SHAP over original fields. Codes point to complete original values."""
    pipe=m["pipe"]
    cols=list(m["roles"])
    if len(cols)>35:raise ValueError("SHAP limited to 35 predictors")
    ref=m["reference"][cols].sample(min(len(m["reference"]),24),random_state=42)
    examples=pd.concat([x[cols],m["holdout"][cols].head(9)],ignore_index=True)
    pool=pd.concat([ref,examples],ignore_index=True)
    codes=np.repeat(np.arange(len(pool))[:,None],len(cols),axis=1)
    label=pipe.predict(x)[0]
    def score(frame):
        if hasattr(pipe,"predict_proba"):return pipe.predict_proba(frame)[:,list(pipe.classes_).index(label)]
        if hasattr(pipe,"classes_"):return (pipe.predict(frame)==label).astype(float)
        return pipe.predict(frame)
    def predict(a):
        return score(pd.DataFrame({c:pool[c].to_numpy()[a[:,j].astype(int)] for j,c in enumerate(cols)}))
    if os.getenv("RENDER_EXTERNAL_HOSTNAME") and len(cols)<=6:
        # Exact interventional Shapley values over the same empirical background.
        from math import comb
        n=len(cols)
        masks=np.arange(1<<n)
        present=(masks[:,None] & (1<<np.arange(n)))!=0
        values=np.zeros((len(examples),n))
        for row,example in enumerate(codes[len(ref):]):
            mixed=np.where(present[:,None,:],example,codes[None,:len(ref),:])
            scores=predict(mixed.reshape(-1,n)).reshape(len(masks),len(ref)).mean(axis=1)
            base=float(scores[0])
            for j in range(n):
                for k in masks[~present[:,j]]:
                    values[row,j]+=(scores[k|(1<<j)]-scores[k])/(n*comb(n-1,int(present[k].sum())))
    else:
        import shap
        explainer=shap.PermutationExplainer(predict,codes[:len(ref)],feature_names=cols,seed=42)
        result=explainer(codes[len(ref):],max_evals=3*(2*len(cols)+1),silent=True)
        values=result.values
        base=float(result.base_values[0])
    actual=float(score(x)[0])
    if not np.isclose(base+values[0].sum(),actual,atol=1e-5):raise ValueError("SHAP additivity check failed")
    return dict(label=str(label),baseline=base,score=actual,fields=cols,local=values[0].tolist(),
                mean_absolute=np.abs(values).mean(axis=0).tolist(),points=values.tolist(),sample=len(examples))

def experiment():
    rng=np.random.default_rng(42)
    severity=rng.uniform(size=3000)
    assigned=rng.binomial(1,.5,len(severity))
    effect=np.where(severity>.5,3.,-1.)
    outcome=5+4*severity+assigned*effect+rng.normal(size=len(effect))
    return pd.DataFrame(dict(severity=severity,treatment=assigned,outcome=outcome,true_effect=effect))

def treatment(d,t,y):
    if t==y or set(d[t].dropna().unique())!={0,1}:raise ValueError("Select distinct binary assignment and numeric outcome columns")
    groups=[pd.to_numeric(d.loc[d[t]==i,y].dropna()) for i in [0,1]]
    if min(map(len,groups))<30:raise ValueError("At least 30 observations per arm required")
    diff=groups[1].mean()-groups[0].mean()
    se=np.sqrt(sum(g.var()/len(g) for g in groups))
    return dict(estimate=diff,confidence_95=[diff-1.96*se,diff+1.96*se],arm_counts=list(map(len,groups)),
        assumptions="Independent randomized units, consistent outcomes, no interference, no selective attrition. Large-sample interval.")
