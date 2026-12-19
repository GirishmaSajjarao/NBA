import pandas as pd, re

ROLES = [
    "numeric",
    "category",
    "boolean",
    "identifier",
    "date",
    "datetime",
    "text",
    "high cardinality",
    "constant",
    "ignore",
]


def dates(s):
    return pd.to_datetime(s, errors="coerce", format="mixed", utc=True)


def infer(s):
    x = s.dropna().head(3000)
    t = x.astype(str)
    u = x.nunique()
    if s.nunique() < 2:
        return "constant", 1.0
    if re.search(r"(^|[ _-])(id|uuid|identifier|key)$", str(s.name), re.I):
        return "identifier", 0.92
    if pd.api.types.is_datetime64_any_dtype(x):
        return "datetime", 1.0
    if set(t.str.lower().unique()) <= set("true false yes no 0 1".split()):
        return "boolean", 0.95
    if (
        t.str.contains(r"\d[-/:]\d", regex=True).mean() > 0.7
        and not pd.api.types.is_numeric_dtype(x)
        and dates(x).notna().mean() > 0.83
    ):
        return ("datetime" if t.str.contains(":").any() else "date"), 0.88
    if pd.to_numeric(x, errors="coerce").notna().mean() > 0.92:
        if (
            u == len(x) > 8
            and pd.to_numeric(x, errors="coerce").diff().dropna().nunique() == 1
        ):
            return "identifier", 0.7
        return "numeric", 0.94
    if (
        (t.str.split().str.len().mean() >= 2 and u > 12 and t.str.len().mean() > 14)
        or t.str.split().str.len().mean() >= 3
        or t.str.len().mean() > 60
    ):
        return "text", 0.82
    if u > 10 and u / len(x) > 0.85:
        return "identifier", 0.78
    if u > 100 and u / len(x) > 0.35:
        return "high cardinality", 0.73
    return "category", 0.83


def discover(df, override=None):
    rows = []
    for c, x in df.items():
        r, p = infer(x)
        r = (override or {}).get(c, r)
        private = bool(
            re.search(
                "email|phone|address|name|password|secret|token|aadhaar|ssn", c, re.I
            )
            or x.dropna().astype(str).head(100).str.contains(r"@|^\+?\d{10,15}$").any()
        )
        rows.append(
            dict(
                field=c,
                dtype=str(x.dtype),
                role=r,
                missing_pct=round(100 * x.isna().mean(), 2),
                unique=x.nunique(),
                examples=(
                    "Masked"
                    if private
                    else ", ".join(x.dropna().astype(str).unique()[:3])[:100]
                ),
                sensitive=private,
                transformation={
                    "text": "Confirm TF-IDF",
                    "category": "One-hot",
                    "boolean": "One-hot",
                    "numeric": "Median + scale",
                    "date": "Opt-in calendar",
                    "datetime": "Opt-in calendar",
                }.get(r, "Exclude"),
                confidence=p if c not in (override or {}) else None,
            )
        )
    return pd.DataFrame(rows).set_index("field")
