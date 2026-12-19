import pandas as pd, streamlit as st, plotly.express as px
from src.recommendation_engine import recommend
from src.genai_recommender import explain, evidence
from src.orchestrator import save_records
from .theme import metrics
from .sidebar import go


def dashboard(s):
    records = s.get("records", [])
    if not records:
        st.info("No decisions yet. Generate suggestions or score an unlabeled batch.")
        return
    df = pd.DataFrame(records)
    metrics(
        {
            "Eligible": len(s["inputs"]),
            "Generated": len(df),
            "Flagged": int(df.requires_human_review.sum()),
            "Reviewed": len(set(a["record_id"] for a in s["reviews"])),
        }
    )
    for col, k, label in zip(
        st.columns(3),
        ["priority", "ml_predicted_action", "supporting_keywords"],
        ["Priority", "Predictions", "Supporting terms"],
    ):
        counts = df[k].explode().value_counts().head(8)
        if len(counts):
            col.plotly_chart(
                px.bar(
                    x=counts.index,
                    y=counts.values,
                    title=label,
                    labels={"x": "", "y": ""},
                ).update_layout(height=265, margin=dict(l=5, r=5, t=40, b=10)),
                key=k,
            )
        else:
            col.info("No " + label.lower() + " available")
    a, b, c = st.columns(3)
    q = a.text_input("Search records")
    priority = b.multiselect("Priority", df.priority.unique())
    review = c.selectbox("Review flags", ["All", "Flagged", "Unflagged"])
    a, b, c = st.columns(3)
    actions = a.multiselect("Action", df.recommended_action.unique())
    labels = b.multiselect(
        "Predicted class or value", df.ml_predicted_action.dropna().unique()
    )
    minimum = c.slider("Minimum probability", 0.0, 1.0, 0.0)
    if q:
        df = df[
            df[["record_id", "recommended_action", "next_step"]]
            .astype(str)
            .apply(lambda x: x.str.contains(q, case=False, regex=False))
            .any(axis=1)
        ]
    for k, v in [
        ("priority", priority),
        ("recommended_action", actions),
        ("ml_predicted_action", labels),
    ]:
        if v:
            df = df[df[k].isin(v)]
    if review != "All":
        df = df[df.requires_human_review == (review == "Flagged")]
    if minimum:
        df = df[df.ml_confidence >= minimum]
    if df.empty:
        st.info("No matching decisions")
        return
    grid = st.dataframe(
        df[
            [
                "record_id",
                "recommended_action",
                "next_step",
                "priority",
                "ml_confidence",
                "requires_human_review",
            ]
        ].set_axis(
            [
                "Record",
                "Recommended action",
                "Next step",
                "Priority",
                "Confidence",
                "Review",
            ],
            axis=1,
        ),
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
    )
    pos = grid.selection.rows[0] if grid.selection.rows else 0
    i = int(df.index[min(pos, len(df) - 1)])
    r = records[i]
    rid = r["record_id"]
    with st.container(border=True):
        s["selected_record"] = rid
        st.subheader(rid)
        st.write(r["recommended_action"])
        st.info(r["next_step"])
        st.write(r["rationale"])
        st.json(r)
        if s.get("model"):
            from src.intelligence import sensitivity, neighbors
            with st.expander("Compare input contributions and nearest training examples"):
                if st.button("Inspect local evidence",key="local"+rid):
                    selected=s["inputs"].iloc[[i]]
                    st.caption("Change from replacing each input with its training median or mode. Not causal.")
                    st.dataframe(sensitivity(s["model"],selected))
                    st.caption("Cosine similarity in model feature space. Similar cases cannot establish treatment effects.")
                    st.dataframe(neighbors(s["model"],selected))
        st.write("Source values")
        st.dataframe(s["inputs"].iloc[[i]])
        if "original" in s:
            st.dataframe(s["original"].iloc[[i]])
        st.write(
            [a for a in s["reviews"] if a["record_id"] == rid] or "Awaiting review"
        )
        if s.get("external"):
            st.warning(
                "Gemini receives only the following payload. Check for sensitive labels or terms before sending."
            )
            st.json(evidence(r))
            if st.button("I consent to send this evidence to Gemini", key="send" + rid):
                s["explanations"][rid] = explain(r, True)
        if rid in s["explanations"]:
            st.text(s["explanations"][rid])
        if s.get("external"):
            import os
            if all(os.getenv(k) for k in ["OPENAI_API_KEY","OPENAI_MODEL","OPENAI_BASE_URL"]):
                from src.genai_recommender import Compatible
                st.text(os.environ["OPENAI_BASE_URL"])
                if st.button("I consent to send the displayed evidence to this endpoint",key="compatible"+rid):
                    s["explanations"][rid]=explain(r,True,Compatible())
                    st.text(s["explanations"][rid])
        go("Human Review")


def show(s):
    m = s.get("model")
    st.caption("Model · " + (m["winner"] if m else "Local rules only"))
    if m and hasattr(m["pipe"], "classes_"):
        with st.expander("Approve a response for a predicted label"):
            label = st.selectbox("Forecast label", m["pipe"].classes_)
            action = st.text_input("Approved action")
            step = st.text_input("Next step")
            if st.button("Approve mapping") and action.strip() and step.strip():
                s.setdefault("rules", {})[str(label)] = (action, step)
            st.json(s.get("rules", {}))
            st.caption(
                "Mappings apply on the next generation. Export prior reviews before replacing results."
            )
        if m["config"]["objective"] != "Next event":
            with st.expander("Rank approved interventions using historical outcomes"):
                st.caption("Overrides direct mappings for this run. Lower operator order wins. Ties use observed rates with 10+ examples. All require review.")
                d=s["raw"]
                a=st.selectbox("Action taken",d.columns)
                o=st.selectbox("Subsequent outcome",[c for c in d if c!=a])
                goal=st.selectbox("Desired outcome",d[o].dropna().astype(str).unique())
                label2=st.selectbox("Required prediction",m["pipe"].classes_)
                name=st.selectbox("Permit historical action",d[a].dropna().astype(str).unique())
                field=st.selectbox("Require input field",[None]+list(m["roles"]))
                equals=st.text_input("Must equal (exact text)")
                order=st.number_input("Operator order",1,100)
                todo=st.text_input("Operational instruction")
                if st.button("Authorize option") and todo.strip() and name and goal:
                    cfg=dict(action=a,outcome=o,desired=goal)
                    if cfg!=s.get("policy_config"):
                        s["policies"]=[]
                    s["policy_config"]=cfg
                    s["policies"].append(dict(name=name,label=str(label2),step=todo,field=field,equals=equals,order=order))
                if st.button("Remove ranked policies"):
                    s.pop("policies",None)
                    s.pop("policy_config",None)
                st.json(s.get("policies",[]))
    if m is not None:
        x = m["pending"]
        if x.empty:
            st.info(
                "All outcomes are already known. Upload new unlabeled rows for predictions."
            )
            go("Batch Prediction")
    else:
        x = s["raw"]
    texts = [
        c
        for c, r in (m["roles"] if m else s["profile"].role.to_dict()).items()
        if r == "text"
    ]
    if not m:
        texts = st.multiselect("Include keyword evidence", texts)
    if len(x) and st.button(f"Generate for {len(x):,} eligible rows", type="primary"):
        records = recommend(x, m, s.get("rules"), s.get("threshold", 0.7), texts=texts)
        save_records(s, x, records, s["raw"].loc[x.index])
    dashboard(s)
