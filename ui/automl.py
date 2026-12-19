import streamlit as st, plotly.express as px, pandas as pd
from src.automl import train
from src.orchestrator import commit
from .sidebar import go


def target(s):
    d = s["raw"]
    p = s["profile"]
    st.write(
        "Suggestions are hypotheses. Confirm the business meaning and observation time yourself."
    )
    st.dataframe(s["targets"], hide_index=True)
    if s["targets"].empty:
        st.warning(
            "No well-supported candidates. Check sample size, repeated labels, identifiers and missing outcomes."
        )
    if s.get("cfg"):
        st.info(
            "Saved objective: "
            + s["cfg"]["objective"]
            + " · "
            + s["cfg"]["target"]
            + ". Changes apply on confirmation."
        )
    obj = st.selectbox(
        "Prediction objective",
        ["Explore only", "Classification", "Regression", "Next event", "Historical action"],
    )
    if obj == "Explore only":
        st.info(
            "Without a confirmed outcome, use transparent data-quality suggestions. Collect dated observations of subsequent actions for supervised learning."
        )
        if st.button("Reject targets and clear fitted model"):
            commit(s, "cfg", None)
        go("Next Best Action")
        return
    t = st.selectbox(
        "Outcome or event", list(dict.fromkeys(list(s["targets"].field) + list(d)))
    )
    st.dataframe(d[t].value_counts().head(15))
    st.caption(
        f"{d[t].isna().sum()} unlabeled rows · {d[t].nunique()} distinct outcomes"
    )
    entity = st.selectbox("Entity key", [None] + [c for c in d if c != t])
    time = st.selectbox(
        "Observation time", [None] + [c for c in d if c not in [t, entity]]
    )
    if time:
        st.info(
            "Time takes precedence over grouping. Earlier rows train the model. Later rows test it."
        )
    seq = obj == "Next event"
    cols = []
    bins = frequency = False
    if seq:
        st.write(
            "The latest row per entity is reserved for prediction. Tied timestamps must be resolved first."
        )
    else:
        avail = [
            c
            for c in d
            if c not in (t, time, entity)
            and p.role[c]
            in ["numeric", "category", "boolean", "text", "date", "datetime"]
        ]
        cols = st.multiselect(
            "Features available at prediction time",
            avail,
            [
                c
                for c in avail
                if not p.sensitive[c]
                and p.role[c] in ("numeric", "category", "boolean")
            ],
        )
        frequency = st.checkbox("Add training category frequencies")
        bins = st.checkbox("Add quantile bins")
    if st.button("Confirm objective", type="primary"):
        if p.role[t] in (
            "identifier",
            "constant",
            "ignore",
            "high cardinality",
            "date",
            "datetime",
            "text",
        ):
            raise ValueError(
                "Confirm this field as numeric, categorical or Boolean in Data Discovery before modeling."
            )
        if seq and not (entity and time):
            raise ValueError("Select entity and timestamp")
        if not seq and not cols:
            raise ValueError("Choose predictor fields")
        commit(
            s,
            "cfg",
            dict(
                target=t,
                objective=obj,
                entity=entity,
                time=time,
                roles={c: p.role[c] for c in cols},
                bins=bins,
                frequency=frequency,
            ),
        )
        st.success("Objective saved")
    go("AutoML Laboratory")


def show(s):
    if not s.get("cfg"):
        go("Target Discovery")
        return
    st.json(s["cfg"])
    st.caption(
        "Lower MAE wins for regression. Higher macro F1 gives each class equal weight. Final holdout rows are excluded from selection."
    )
    seconds = st.slider(
        "Search budget in seconds · checked between candidates", 5, 600, 90
    )
    approve = st.checkbox("Activate the validation winner after training", value=False)
    if st.button("Compare models", type="primary"):
        bar = st.progress(0.0)
        m = train(
            s["raw"], s["cfg"], seconds, lambda f, name: bar.progress(f, text=name)
        )
        s["candidate"] = m
        if approve:
            commit(s, "model", s.pop("candidate"))
        bar.progress(1.0, text="Holdout evaluated")
    if "candidate" in s:
        st.write("Candidate awaiting activation", s["candidate"]["winner"])
        st.dataframe(s["candidate"]["comparison"])
        if st.button("Activate candidate"):
            commit(s, "model", s.pop("candidate"))
            st.rerun()
    if "model" in s:
        st.dataframe(s["model"]["comparison"])
        go("Model Evaluation")


def evaluation(s):
    if "model" not in s:
        go("AutoML Laboratory")
        return
    m = s["model"]
    st.subheader(m["winner"])
    for w in m["warnings"]:
        st.warning(w)
    st.write(m["split"])
    st.caption("Training label counts or regression median")
    st.write(m["history"])
    st.caption(
        "Baseline uses the training majority class or median. Spread is the standard deviation across validation folds."
    )
    st.plotly_chart(
        px.bar(
            m["comparison"],
            x="model",
            y="score",
            error_y="spread",
            title="Validation · " + m["split"]["metric"],
        )
    )
    a = m["metrics"]
    st.json({k: v for k, v in a.items() if k not in ["confusion", "classes", "labels"]})
    if "confusion" in a:
        st.plotly_chart(
            px.imshow(
                a["confusion"],
                x=a["labels"],
                y=a["labels"],
                text_auto=True,
                labels=dict(x="Predicted", y="Observed"),
            )
        )
        st.dataframe(pd.DataFrame(a["classes"]).T)
    if hasattr(m["pipe"],"predict_proba") and "holdout" in m:
        import numpy as np
        pred=m["pipe"].predict_proba(m["holdout"])
        scores=pred.max(axis=1)
        st.plotly_chart(px.histogram(x=scores,nbins=15,title="Maximum holdout probability"))
        correct=m["pipe"].classes_[pred.argmax(axis=1)]==m["actual"].to_numpy()
        curve=pd.DataFrame(dict(score=scores,correct=correct)).groupby(pd.cut(scores,np.linspace(0,1,11),include_lowest=True),observed=True).agg(confidence=("score","mean"),accuracy=("correct","mean"),count=("correct","size"))
        fig=px.scatter(curve,x="confidence",y="accuracy",size="count",range_x=[0,1],range_y=[0,1],title="Holdout calibration by confidence bin")
        fig.add_shape(type="line",x0=0,y0=0,x1=1,y1=1,line_dash="dot")
        st.plotly_chart(fig)
    if m["importance"]:
        st.write("Feature importance or absolute coefficients")
        st.bar_chart(pd.Series(m["importance"]))
    go("Next Best Action")
