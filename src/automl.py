import time as clock
import pandas as pd, numpy as np
from sklearn import (
    ensemble as en,
    linear_model as lm,
    tree,
    svm,
    model_selection as ms,
    metrics,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.base import clone
from threadpoolctl import threadpool_limits
from .feature_engineering import preprocessing
from .model_evaluation import evaluate, importance
from .sequence_builder import sequence, SEQ
from .discovery import dates
from config import SEED


class BlockClassifier(lm.SGDClassifier):
    """Incremental sparse classifier. Every fold owns its fitted preprocessing."""
    def fit(self,X,y):
        classes=np.unique(y)
        for start in range(0,len(y),512):
            self.partial_fit(X[start:start+512],np.asarray(y)[start:start+512],classes=classes)
        return self

def dense(x):
    if x.shape[0] * x.shape[1] > 3000000:
        raise ValueError("Dense memory cap")
    return x.toarray() if hasattr(x, "toarray") else x


def models(reg, wide):
    seed = dict(random_state=SEED)
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.naive_bayes import GaussianNB
    if reg:
        opts = [
            lm.Ridge(solver="lsqr"),
            lm.LinearRegression(),
            lm.Lasso(max_iter=2000),
            lm.ElasticNet(max_iter=2000),
            lm.Ridge(alpha=10, solver="lsqr"),
            en.RandomForestRegressor(n_estimators=50, **seed),
            en.ExtraTreesRegressor(n_estimators=50, **seed),
            tree.DecisionTreeRegressor(max_depth=7, **seed),
        ]
        boosts = [
            en.HistGradientBoostingRegressor(max_iter=50, **seed),
            en.GradientBoostingRegressor(n_estimators=50, **seed),
        ]
    else:
        opts = [
            lm.LogisticRegression(max_iter=700, **seed),
            lm.LogisticRegression(C=0.3, class_weight="balanced", max_iter=700, **seed),
            svm.LinearSVC(**seed),
            en.RandomForestClassifier(n_estimators=50, **seed),
            en.ExtraTreesClassifier(n_estimators=50, **seed),
            tree.DecisionTreeClassifier(max_depth=7, **seed),
        ]
        boosts = [
            en.HistGradientBoostingClassifier(max_iter=50, **seed),
            en.GradientBoostingClassifier(n_estimators=50, **seed),
        ]
    if not reg and not wide:
        boosts.extend([KNeighborsClassifier(n_neighbors=5), GaussianNB()])
    for i, m in enumerate(opts + ([] if wide else boosts)):
        yield type(m).__name__ + f" #{i+1}", m, m in boosts


def split(y, groups=None, times=None, ends=None, reg=False):
    ix = np.arange(len(y))
    if times is not None:
        levels = times.sort_values().unique()
        if len(levels) < 4:
            raise ValueError("Need more distinct times")
        cutoff = levels[int(0.8 * len(levels))]
        return ix[(ends if ends is not None else times) < cutoff], ix[times >= cutoff]
    if groups is not None:
        return next(
            ms.GroupShuffleSplit(1, test_size=0.2, random_state=SEED).split(
                ix, y, groups
            )
        )
    return ms.train_test_split(
        ix, test_size=0.25, random_state=SEED, stratify=None if reg else y
    )


@threadpool_limits.wrap(limits=1)
def train(d, cfg, seconds=90, progress=None, stop=lambda:False):
    start = clock.monotonic()
    target = cfg["target"]
    reg = cfg["objective"] == "Regression"
    seq = cfg["objective"] == "Next event"
    entity = cfg.get("entity")
    time = cfg.get("time")
    roles = cfg["roles"]
    ends = times = groups = None
    if seq:
        X, y, ends = sequence(d, entity, time, target)
        times = X.as_of
        roles = SEQ
    else:
        if (
            target in roles
            or entity in roles
            or time in roles
            or target in [entity, time]
        ):
            raise ValueError("Separate target, split keys and features")
        X = d[list(roles)]
        y = d[target]
        if time:
            times = dates(d[time])
        elif entity:
            groups = d[entity]
    if any(z is not None and z.isna().any() for z in (times, groups)):
        raise ValueError("Invalid split key or timestamp")
    valid = y.notna()
    pending = X.loc[~valid]
    X = X.loc[valid]
    y = y[valid].astype(float if reg else str)
    if len(y) < 16 or y.nunique() < 2:
        raise ValueError("Need ≥16 observed labels and at least two outcomes")
    if not reg and (y.nunique() > min(80, len(y) // 3) or y.value_counts().min() < 2):
        raise ValueError(
            "Too few examples per class. Collect more outcomes or check objective."
        )
    if len(X) > 50000:
        raise ValueError(
            "Train on up to 50,000 labeled rows. Select a representative subset."
        )
    warnings = []
    if d.duplicated().any() and not seq:
        warnings.append(
            "Exact duplicate observations can inflate validation results. Check your source."
        )
    if not reg and y.value_counts(normalize=True).max() > 0.8:
        warnings.append("High class imbalance. Inspect per-class recall.")
    if not seq and not entity and not time:
        warnings.append(
            "Random validation assumes independent rows. For repeated entities or time series use the appropriate split key."
        )
    for c in X:
        if not seq and X[c].astype(str).equals(y.astype(str)):
            raise ValueError(f"{c} duplicates target")
        if (
            not seq
            and not reg
            and roles[c] in ("category", "boolean")
            and X[c].nunique() == y.nunique()
            and y.groupby(X[c]).nunique().eq(1).all()
        ):
            warnings.append(
                f"{c} perfectly maps to the target. Investigate potential leakage."
            )
        if (
            not seq
            and reg
            and roles[c] == "numeric"
            and abs(pd.to_numeric(X[c], errors="coerce").corr(y)) > 0.995
        ):
            warnings.append(f"{c} nearly duplicates the outcome. Check for leakage.")
    keys = [None if z is None else z.loc[X.index] for z in [groups, times, ends]]
    tr, te = split(y, *keys, reg)
    if len(te) < 2 or len(tr) < 8 or y.iloc[tr].nunique() < 2:
        raise ValueError("Insufficient training or test history after split")
    xt = X.iloc[tr]
    yt = y.iloc[tr]
    if times is None and groups is None and (reg or yt.value_counts().min() >= 3):
        cv = (
            ms.KFold(3, shuffle=True, random_state=SEED)
            if reg
            else ms.StratifiedKFold(3, shuffle=True, random_state=SEED)
        )
        folds = list(cv.split(xt, yt))
        validation = "3-fold"
    else:
        folds = [split(yt, *[z.iloc[tr] if z is not None else None for z in keys], reg)]
        validation = "inner holdout"
    score = "MAE" if reg else "Macro F1"
    rows = []
    best = None
    opts = list(
        models(
            reg,
            "text" in roles.values()
            or len(roles) > 40
            or len(y) > 10000
            or (not reg and y.nunique() > 10),
        )
    )
    if cfg.get("streamed") and not reg:
        opts.insert(0,("Incremental logistic",BlockClassifier(loss="log_loss",random_state=SEED),False))
    trials=[]
    if cfg.get("trials"):
        from .advanced import tune
        tuned,trials=tune(xt,yt,folds,roles,cfg,reg,seconds*.7,stop)
        if tuned is not None:
            complete=[r for r in trials if r["state"]=="COMPLETE"]
            top=(min if reg else max)(complete,key=lambda t:t["value"])
            name="Optuna "+top["params"]["family"]+" #"+str(top["number"])
            rows.append(dict(model=name,score=top["value"],spread=float(np.std(top["folds"]))))
            best=(top["value"] if reg else -top["value"],name,tuned)
    for i, (name, m, convert) in enumerate(opts):
        if stop():raise InterruptedError("Cancelled or memory budget exceeded")
        if clock.monotonic() - start > seconds:
            warnings.append("Search budget reached")
            break
        if progress:
            progress(i / len(opts), name)
        pipe = make_pipeline(
            preprocessing(roles, cfg.get("bins", False), cfg.get("frequency", False)),
            FunctionTransformer(dense) if convert else "passthrough",
            m,
        )
        try:
            scores = []
            for a, b in folds:
                if not len(b) or len(a) < 3 or yt.iloc[a].nunique() < 2:
                    raise ValueError("Insufficient inner training history")
                pred = clone(pipe).fit(xt.iloc[a], yt.iloc[a]).predict(xt.iloc[b])
                scores.append(
                    metrics.mean_absolute_error(yt.iloc[b], pred)
                    if reg
                    else metrics.f1_score(yt.iloc[b], pred, average="macro")
                )
            avg = float(np.mean(scores))
            loss = avg if reg else -avg
            rows.append(dict(model=name, score=avg, spread=float(np.std(scores))))
            if best is None or loss < best[0]:
                best = (loss, name, pipe)
        except (ValueError, TypeError, ArithmeticError, MemoryError) as e:
            warnings.append(name + " · " + str(e)[:180])
    if not best:
        raise ValueError(
            "No valid fit. Check text vocabulary and split. " + str(warnings[:2])
        )
    _, winner, pipe = best
    if stop():raise InterruptedError("Cancelled or memory budget exceeded")
    pipe.fit(xt, yt)
    result = evaluate(pipe, X.iloc[te], y.iloc[te], reg)
    baseline = (
        metrics.mean_absolute_error(y.iloc[te], np.full(len(te), yt.median()))
        if reg
        else metrics.f1_score(
            y.iloc[te], [yt.mode().iloc[0]] * len(te), average="macro"
        )
    )
    weak = (
        result["MAE"] >= baseline
        if reg
        else result["macro_F1"] <= baseline or result["macro_F1"] < 0.5
    )
    if not reg and set(y.iloc[te]) - set(yt):
        warnings.append("Some holdout labels never appeared in training.")
        weak = True
    if weak:
        warnings.append(
            "Weak holdout performance. Check class support, drift and predictors. Review every prediction."
        )
    meta = dict(
        strategy=(
            "chronological"
            if times is not None
            else "grouped" if groups is not None else "random" if reg else "stratified"
        ),
        validation=validation,
        metric=score,
        validation_unique=len(set(int(i) for _,b in folds for i in b)),
        validation_folds=[len(b) for _,b in folds],
        train=len(tr),
        test=len(te),
        purged=len(y) - len(tr) - len(te),
        baseline=baseline,
    )
    if times is not None:
        meta.update(
            last_train_label=str((keys[2] if seq else keys[1]).iloc[tr].max()),
            first_test=str(keys[1].iloc[te].min()),
        )
    if times is not None and len(pending):
        cutoff = pd.Timestamp(meta["last_train_label"])
        observation = pending.as_of if seq else times.loc[pending.index]
        eligible = observation > cutoff
        if not eligible.all():
            warnings.append(
                f"{(~eligible).sum()} pending observations excluded because their dates overlap training history."
            )
            pending = pending.loc[eligible]
    from uuid import uuid4
    from .utils import now
    return dict(
        version=uuid4().hex[:12], trained=now(), seconds=clock.monotonic()-start,
        holdout=X.iloc[te], actual=y.iloc[te],
        pipe=pipe,
        roles=roles,
        config=cfg,
        trials=trials,comparison=pd.DataFrame(rows),
        winner=winner,
        metrics=result,
        split=meta,
        warnings=warnings,
        weak=weak,
        importance=importance(pipe),
        pending=pending,
        history=yt.value_counts().to_dict() if not reg else {"median": yt.median()},
        reference=xt, training_labels=yt,
    )
