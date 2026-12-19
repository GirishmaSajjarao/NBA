import pandas as pd, numpy as np
from .sequence_builder import sequence
from .discovery import dates
from .recommendation_engine import recommend


def batch(model, d, rules=None, threshold=0.7, force=False, allow=False):
    cfg = model["config"]
    roles = model["roles"]
    notes = []
    bad = pd.Series(False, index=d.index)
    if cfg["objective"] == "Next event":
        x, y, _ = sequence(d, cfg["entity"], cfg["time"], cfg["target"])
        x = x.loc[y.isna()]
        bad = bad.loc[x.index]
        if (x.history < 2).any():
            raise ValueError("Provide at least two events per entity in this batch")
        if (x.as_of <= pd.Timestamp(model["split"]["last_train_label"])).any():
            raise ValueError("Forecast times must follow training labels")
    else:
        missing = set(roles) - set(d)
        extra = set(d) - set(roles)
        if extra:
            notes.append("Ignored extra fields: " + ", ".join(sorted(extra)))
        if missing:
            if not allow or len(missing) == len(roles):
                raise ValueError(
                    "Missing expected fields: " + ", ".join(sorted(missing))
                )
            notes.append("Absent inputs imputed. All predictions flagged for review.")
            force = True
        x = d.reindex(columns=list(roles)).copy()
        for c, r in roles.items():
            if r in ["numeric", "date", "datetime"]:
                a = (
                    pd.to_numeric(x[c], errors="coerce").replace(
                        [np.inf, -np.inf], np.nan
                    )
                    if r == "numeric"
                    else dates(x[c])
                )
                invalid = x[c].notna() & a.isna()
                if invalid.any():
                    if not allow:
                        raise ValueError(f"Incompatible {c} in {invalid.sum()} rows")
                    notes.append(f"{c}: {invalid.sum()} invalid values imputed")
                    bad |= invalid
                x[c] = a
            if r in ("category", "boolean"):
                unknown = x[c].notna() & ~x[c].astype(str).isin(
                    model["reference"][c].astype(str)
                )
                if unknown.any():
                    notes.append(f"{c}: {unknown.sum()} unseen values flagged")
                    bad |= unknown
    rows = recommend(
        x, model, rules, threshold, force, [c for c in roles if roles[c] == "text"], "B"
    )
    for r, flag in zip(rows, bad):
        if flag:
            r["requires_human_review"] = True
            r["limitations"].append("Unseen category or incompatible input.")
    return x, rows, notes
