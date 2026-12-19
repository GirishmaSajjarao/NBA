import numpy as np, pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import (
    StandardScaler,
    OneHotEncoder,
    KBinsDiscretizer,
    FunctionTransformer,
)
from sklearn.pipeline import make_pipeline, FeatureUnion
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from .discovery import dates
from .nlp_keywords import vector


class Derive(TransformerMixin, BaseEstimator):
    def __init__(self, roles):
        self.roles = roles

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        out = {}
        for i, (c, r) in enumerate(self.roles.items()):
            x = X[c]
            key = f"f{i}"
            if r == "numeric":
                z = (
                    pd.to_numeric(x, errors="coerce")
                    .astype(float)
                    .replace([np.inf, -np.inf], np.nan)
                )
                out[key] = z
                out[key + "_log"] = np.sign(z) * np.log1p(z.abs())
            if r in ("boolean", "category"):
                out[key] = (
                    x.astype("string").str.strip().fillna("__missing__").astype(str)
                )
            if r in ("date", "datetime"):
                z = dates(x)
                for attr in ["year", "month", "day", "weekday", "quarter", "hour"]:
                    out[key + "_" + attr] = getattr(z.dt, attr)
            if r == "text":
                z = x.astype("string").fillna("").astype(str)
                out[key] = z
                out[key + "_chars"] = z.str.len()
                out[key + "_words"] = z.str.split().str.len()
        dates_used = [c for c, r in self.roles.items() if r in ("date", "datetime")]
        for j, c in enumerate(dates_used[1:], 1):
            out[f"duration{j}"] = (
                dates(X[c]) - dates(X[dates_used[0]])
            ).dt.total_seconds() / 86400
        return pd.DataFrame(out, index=X.index)


def preprocessing(roles, bins=False, frequency=False):
    spec = []
    cat = []
    num = []
    for i, r in enumerate(roles.values()):
        k = f"f{i}"
        if r == "numeric":
            num.extend([k, k + "_log"])
        if r in ("date", "datetime"):
            num.extend(
                [
                    k + "_" + v
                    for v in ["year", "month", "day", "weekday", "quarter", "hour"]
                ]
            )
        if r in ("boolean", "category"):
            cat.append(k)
        if r == "text":
            spec.append((k, vector(), k))
            num.extend([k + "_chars", k + "_words"])
    num.extend(
        f"duration{j}"
        for j in range(1, sum(r in ("date", "datetime") for r in roles.values()))
    )
    if cat and frequency:
        from feature_engine.encoding import CountFrequencyEncoder

        spec.append(
            (
                "frequency",
                CountFrequencyEncoder(
                    encoding_method="frequency",
                    unseen="encode",
                    variables=cat,
                    ignore_format=True,
                ),
                cat,
            )
        )
    if cat:
        spec.append(
            ("labels", OneHotEncoder(handle_unknown="ignore", max_categories=64), cat)
        )
    if num:
        scaler = StandardScaler()
        if bins:
            scaler = FeatureUnion(
                [
                    ("scale", scaler),
                    (
                        "bins",
                        KBinsDiscretizer(
                            n_bins=5, quantile_method="linear", random_state=42
                        ),
                    ),
                ]
            )
        spec.append(
            (
                "numbers",
                make_pipeline(
                    SimpleImputer(
                        strategy="median", keep_empty_features=True, add_indicator=True
                    ),
                    scaler,
                ),
                num,
            )
        )
    if not spec:
        raise ValueError("Select usable predictors")
    return make_pipeline(Derive(roles), ColumnTransformer(spec, sparse_threshold=1.0))
