import re, pandas as pd


def candidates(d, p):
    rows = []
    # Explain associations for exploration only. Never use them for automatic feature selection.
    numeric = p.index[(p.role == "numeric") & ~p.sensitive].tolist()[:40]
    corr = (
        d[numeric]
        .head(3000)
        .apply(pd.to_numeric, errors="coerce")
        .corr(min_periods=10)
        .abs()
    )
    repeat = any(
        p.loc[k, "role"] == "identifier" and p.loc[k, "unique"] < len(d) for k in d
    )
    for c, x in d.items():
        n = x.count()
        u = x.nunique()
        r = p.loc[c, "role"]
        if (
            n < 12
            or u < 2
            or r not in ["category", "numeric", "boolean"]
            or p.loc[c, "sensitive"]
        ):
            continue
        name = bool(
            re.search(
                "target|outcome|label|result|response|event|action|status|score",
                c,
                re.I,
            )
        )
        freq = x.value_counts()
        if u <= min(100, n // 3) and freq.min() >= 2:
            kind = "Classification"
            detail = f"{u} classes, largest share {freq.max()/n:.0%}"
        elif r == "numeric" and u > 5:
            kind = "Regression"
            detail = f"{u} numeric levels"
        else:
            continue
        if c in corr:
            links = corr[c].drop(c).dropna()
            if len(links) and links.max() >= 0.5:
                detail += (
                    f" · strongest association {links.idxmax()} (|r|={links.max():.2f})"
                )
        if (
            repeat
            and p.role.isin(["date", "datetime"]).any()
            and kind == "Classification"
        ):
            detail += " · check event order"
        rows.append(
            dict(
                field=c,
                objective=kind,
                reason=("Outcome-like header · " if name else "Possible only · ")
                + detail,
                rank=int(name),
            )
        )
    return (
        pd.DataFrame(rows, columns=["field", "objective", "reason", "rank"])
        .sort_values("rank", ascending=False)
        .drop(columns="rank")
    )
