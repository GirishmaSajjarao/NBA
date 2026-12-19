import numpy as np, pandas as pd
from sklearn.impute import KNNImputer
from .profiling import profile
from .discovery import dates


def clean(
    d,
    roles,
    method="Leave",
    outlier="IQR",
    clip=False,
    k=1.5,
    case=False,
    duplicates=False,
    empty=True,
    value="0",
):
    a = d.copy()
    audit = dict(
        before=profile(d),
        options=dict(
            method=method,
            outlier=outlier,
            clip=clip,
            k=k,
            case=case,
            duplicates=duplicates,
            empty=empty,
            value=value,
        ),
        warnings=[],
        outliers={},
    )
    for c, r in roles.items():
        x = a[c]
        if x.dtype == "object" or pd.api.types.is_string_dtype(x):
            x = x.map(lambda v: v.strip() if isinstance(v, str) else v).replace(
                "", np.nan
            )
            if case and r == "category":
                x = x.astype("string").str.casefold()
        if r == "numeric":
            x = pd.to_numeric(x, errors="coerce").replace([np.inf, -np.inf], np.nan)
        if r in ["date", "datetime"]:
            x = dates(x).dt.tz_localize(None)
        if x.isna().sum() > a[c].isna().sum():
            audit["warnings"].append(f"{c} gained missing values during conversion")
        a[c] = x
    if empty:
        a = a.dropna(axis=1, how="all")
    if duplicates:
        a = a.drop_duplicates()
    if a.empty:
        raise ValueError("No usable data after cleaning")
    num = [c for c in a if roles[c] == "numeric" and a[c].count()]
    for c in num:
        x = a[c]
        l, h = x.quantile([0.25, 0.75])
        scale = h - l
        if outlier == "Z-score":
            l = h = x.mean()
            scale = x.std()
        if outlier == "MAD":
            l = h = x.median()
            scale = (x - l).abs().median() * 1.4826
        lo = l - k * scale
        hi = h + k * scale
        audit["outliers"][c] = int(((x < lo) | (x > hi)).sum())
        if clip and scale > 0:
            a[c] = x.clip(lo, hi)
    if method == "KNN" and num:
        if len(a) > 5000:
            raise ValueError("KNN limited to 5,000 rows")
        a[num] = KNNImputer().fit_transform(a[num])
    for c in a:
        x = a[c]
        if method in ["Mean", "Median"] and c in num:
            a[c] = x.fillna(getattr(x, method.lower())())
        if method == "Mode" and x.count():
            a[c] = x.fillna(x.mode().iloc[0])
        if method == "Constant" and x.isna().any():
            a[c] = x.fillna(
                float(value)
                if c in num
                else pd.Timestamp(value) if roles[c] in ("date", "datetime") else value
            )
    if method in ["ffill", "bfill"]:
        a = getattr(a, method)()
    audit.update(
        after=profile(a),
        removed_duplicates=len(d) - len(a),
        modified=[c for c in d if c not in a or not a[c].equals(d[c])],
        types={
            c: str(d[c].dtype) + " → " + str(a[c].dtype)
            for c in a
            if d[c].dtype != a[c].dtype
        },
    )
    if method != "Leave" or clip:
        audit["warnings"].append(
            "Aggregate cleaning is for exploration only. Training uses original values and fold-specific preprocessing."
        )
    return a.reset_index(drop=True), audit
