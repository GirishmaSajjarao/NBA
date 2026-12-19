from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib, json, sqlite3, joblib, tempfile
from matplotlib.figure import Figure
import pandas as pd, numpy as np
from .security import safe
from .profiling import profile
from .feature_engineering import Derive
from .eda import tables


def dump(obj):
    return json.dumps(obj, default=str, ensure_ascii=False, indent=2)


def secure(df):
    a = df.map(
        lambda v: safe(str(v)) if isinstance(v, (list, dict, pd.Timestamp)) else safe(v)
    )
    a.columns = [safe(str(c)) for c in a.columns]
    return a


def chart(data, title, matrix=False):
    fig = Figure(figsize=(8, 4), layout="constrained")
    ax = fig.subplots()
    if matrix:
        import seaborn as sns

        sns.heatmap(
            np.array(data), ax=ax, cmap="Purples", annot=len(data) < 14, fmt="d"
        )
    else:
        ax.barh(
            [str(k)[:35].replace("$", "") for k in data.index],
            data.values,
            color="#624dde",
        )
    ax.set_title(title)
    buf = BytesIO()
    fig.savefig(buf, format="png")
    return buf.getvalue()


def bundle(s):
    d = s["data"]
    m = s.get("model")
    rows = s.get("records", [])
    files = {}
    errors = []

    def csv(name, a):
        files[name + ".csv"] = secure(a).to_csv(index=False).encode("utf-8-sig")

    def js(name, obj):
        files[name + ".json"] = dump(obj).encode()

    js(
        "metadata",
        dict(
            profile=profile(d),
            columns=s["profile"].reset_index().to_dict("records"),
            candidates=s["targets"].to_dict("records"),
        ),
    )
    js("target", s.get("cfg"))
    js("log", s["log"])
    for section in ["runs","qa","checks","demo","demo_shap","dialog","policies","policy_config","reviews"]:
        js(section,s.get(section,[]))
    js("audit", s.get("audit", {}))
    js(
        "explanations",
        dict(
            records=rows, notes=s.get("explanations", {}), approved=s.get("rules", {})
        ),
    )
    csv("cleaned", d)
    csv(
        "reviews",
        pd.DataFrame(
            s.get("reviews", []),
            columns=["record_id", "status", "action", "step", "comment", "taken", "outcome", "workflow_id", "at"],
        ),
    )
    for i, (c, t) in enumerate(s.get("nlp", {}).items()):
        csv(f"keywords_{i}", t.assign(source=c))
    files["summary.txt"] = dump(profile(d)).encode()
    sheets = {
        "Cleaning": pd.Series(
            {k: str(v) for k, v in s.get("audit", {}).items()}, dtype=object
        ).to_frame("value")
    }
    summaries = s.get("eda") or tables(d.head(s.get("sample", 5000)), s["profile"].role)
    for i, (name, a) in enumerate(summaries.items()):
        sheets[f"EDA {i} " + name[:18]] = a
    for c in d:
        if (
            pd.api.types.is_numeric_dtype(d[c])
            and d[c].count()
            and not pd.api.types.is_bool_dtype(d[c])
        ):
            vals = d[c].replace([np.inf, -np.inf], np.nan).dropna()
            if len(vals):
                files["distribution.png"] = chart(
                    pd.cut(vals, 10).value_counts(sort=False),
                    "Numeric distribution · " + str(c).replace("$", "")[:42],
                )
                break
    files["missing.png"] = chart(
        d.isna().sum().nlargest(14), "Missing entries by field"
    )
    if m:
        p = m["pipe"]
        ref = m["reference"]
        metric = m["metrics"]
        sheets["Comparison"] = m["comparison"]
        sheets["Evaluation"] = pd.Series(
            {k: str(v) for k, v in metric.items()}
        ).to_frame("value")
        files["model.txt"] = dump(
            {
                k: m[k]
                for k in [
                    "winner",
                    "metrics",
                    "split",
                    "importance",
                    "warnings",
                    "roles",
                ]
            }
        ).encode()
        files["comparison.png"] = chart(
            m["comparison"].set_index("model").score, m["split"]["metric"]
        )
        if "confusion" in metric:
            files["confusion.png"] = chart(
                metric["confusion"], "Confusion matrix · observed vs predicted", True
            )
        b = BytesIO()
        joblib.dump(p, b, compress=3)
        files["pipeline.joblib"] = b.getvalue()
        csv("features", Derive(m["roles"]).transform(ref).reset_index(drop=True))
        if "text" in m["roles"].values():
            for i, (field, role) in enumerate(m["roles"].items()):
                if role != "text":
                    continue
                vec = p[0][-1].named_transformers_["f" + str(i)]
                mx = vec.transform(
                    ref[field].astype("string").fillna("").astype(str)
                ).tocoo()
                csv(
                    f"keyword_features_{i}",
                    pd.DataFrame(
                        dict(
                            row=mx.row,
                            term=vec.get_feature_names_out()[mx.col],
                            tfidf=mx.data,
                        )
                    ),
                )
        encoded = p[0].transform(ref)
        if hasattr(encoded, "tocoo"):
            coo = encoded.tocoo()
            csv(
                "encoded_sparse",
                pd.DataFrame({"row": coo.row, "feature": coo.col, "value": coo.data}),
            )
        else:
            csv("encoded", pd.DataFrame(encoded))
        js("feature_names", p[0][-1].get_feature_names_out().tolist())
    if rows:
        a = pd.DataFrame(rows)
        csv("recommendations", a)
        csv(
            "predictions",
            a[
                [
                    "record_id",
                    "ml_predicted_action",
                    "ml_confidence",
                    "predicted_probabilities",
                ]
            ],
        )
        sheets["Recommendations"] = a
        files["priority.png"] = chart(a.priority.value_counts(), "Review priority")
    with sqlite3.connect(":memory:") as db:
        for table in ["log", "reviews", "records"]:
            db.execute(f"CREATE TABLE {table}(payload TEXT)")
            db.executemany(
                f"INSERT INTO {table} VALUES (?)",
                [(dump(r),) for r in s.get(table, [])],
            )
        db.commit()
        if hasattr(db, "serialize"):
            files["history.sqlite"] = db.serialize()
        else:
            files["history.sql"] = "\n".join(db.iterdump()).encode()
    try:
        b = BytesIO()
        with pd.ExcelWriter(b, engine="openpyxl") as writer:
            for k, a in sheets.items():
                t = a.copy()
                t.index = t.index.astype(str)
                t.index.name = None
                t = t.reset_index(allow_duplicates=True)
                secure(t).to_excel(writer, sheet_name=k[:31], index=False)
        files["reports.xlsx"] = b.getvalue()
    except (ValueError, TypeError, OverflowError) as exc:
        errors.append("Excel: " + str(exc)[:120])
    files["project.txt"] = dump(
        dict(
            dataset=s["name"],
            quality=profile(d),
            objective=s.get("cfg"),
            selected=m["winner"] if m else None,
            generated=len(rows),
            review_flags=sum(r["requires_human_review"] for r in rows),
            reviews=len(s.get("reviews", [])),
            limitations="Predictions describe associations. Review interventions independently.",
            errors=errors,
        )
    ).encode()
    from .printing import pdf
    import html
    report=files["project.txt"].decode()+"\n"+dump(dict(metrics=m["metrics"] if m else {},decisions=rows[:25],reviews=s.get("reviews",[])[:25]))
    files["report.html"]=("<meta charset=utf-8><h1>Decision report - first 25 decisions and reviews</h1><pre>"+html.escape(report)+"</pre>").encode()
    files["report.pdf"]=pdf("Decision report - first 25 decisions and reviews",report)
    js(
        "manifest",
        dict(
            sha256={k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
            errors=errors,
        ),
    )
    b = BytesIO()
    with ZipFile(b, "w", ZIP_DEFLATED) as z:
        for k, v in files.items():
            z.writestr(k, v)
    return b.getvalue()
