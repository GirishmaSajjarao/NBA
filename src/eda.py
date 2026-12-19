import pandas as pd
from .discovery import dates


def tables(d, roles):
    t = {
        "Summary": d.describe(include="all").T.astype(str),
        "Missing": d.isna().sum().to_frame("missing"),
    }
    n = d[[c for c in d if roles[c] == "numeric"]].apply(pd.to_numeric, errors="coerce")
    if len(n.columns):
        t.update(Correlation=n.corr(), Skew=n.skew().to_frame("skew"))
    for i, c in enumerate(d):
        x = d[c]
        r = roles[c]
        if r in ("category", "boolean"):
            from statsmodels.stats.proportion import proportion_confint

            counts = x.value_counts().head(100)
            t[f"{i} frequency"] = pd.concat(
                [x.value_counts(), x.value_counts(normalize=True).rename("share")],
                axis=1,
            ).head(100)
            if x.count():
                low, high = proportion_confint(
                    counts.values, x.count(), method="wilson"
                )
                t[f"{i} frequency"]["share 95% low"] = low
                t[f"{i} frequency"]["share 95% high"] = high
        if r in ("date", "datetime"):
            y = dates(x).dropna().sort_values()
            for f in ["%Y-%m", "%Y-W%W", "%A"]:
                t[f"{i} {f}"] = (
                    y.dt.strftime(f).value_counts().sort_index().to_frame("events")
                )
            t[f"{i} gaps"] = y.diff().dt.total_seconds().describe().to_frame("seconds")
        if r == "text":
            tokens = (
                x.dropna()
                .astype(str)
                .str.lower()
                .str.findall(r"\w+")
                .explode()
                .dropna()
            )
            t[f"{i} vocabulary"] = pd.Series(
                {
                    "distinct": tokens.nunique(),
                    "tokens": len(tokens),
                    "missing": x.isna().sum(),
                }
            ).to_frame("count")
            t[f"{i} lengths"] = (
                x.astype("string").str.len().describe().to_frame("characters")
            )
    return t
