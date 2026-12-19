import streamlit as st
from .theme import metrics
from .sidebar import go
from src.profiling import profile


def show(s):
    st.markdown(
        '<div class="hero"><div class="eyebrow">NEXTGEN AI  /  WORKSPACE</div><h2>From Data to Intelligent Decisions</h2>Discover patterns, validate forecasts and review every proposed action.</div>',
        unsafe_allow_html=True,
    )
    from src.vault import catalog
    versions = catalog()
    metrics({"Workspaces":len({v["workspace"] for v in versions}),
             "Datasets":len({v["dataset_id"] for v in versions if v["dataset_id"]}),
             "Registered models":len({v["model_id"] for v in versions if v["model_id"]})})
    if "raw" not in s:
        for col, title, body in zip(
            st.columns(3),
            ["01   Discover", "02   Validate", "03   Decide"],
            [
                "Import a table and confirm what its fields represent.",
                "Choose an outcome and compare models on unseen rows.",
                "Inspect evidence, approve a response and export results.",
            ],
        ):
            with col.container(border=True):
                st.subheader(title)
                st.write(body)
        go("Upload Dataset")
        return
    st.subheader(s["name"])
    stats = profile(s["data"])
    metrics({k.title(): v for k, v in stats.items()})
    st.caption(
        "Quality = 100 × fraction of populated cells × fraction of nonduplicate rows."
    )
    st.progress(
        sum(k in s for k in ["raw", "cfg", "model", "records"]) / 4,
        text="Supervised workflow · import / objective / model / decisions",
    )
    l, r = st.columns(2)
    with l:
        st.subheader("Potential outcomes")
        st.dataframe(s["targets"], hide_index=True)
        go("Target Discovery")
    with r:
        m = s.get("model")
        st.subheader(m["winner"] if m else "No fitted model")
        if m:
            st.write(
                "Holdout",
                {
                    k: v
                    for k, v in m["metrics"].items()
                    if k in ["MAE", "R2", "macro_F1", "accuracy"]
                },
            )
        records = s.get("records", [])
        metrics(
            {
                "Suggestions": len(records),
                "Review flags": sum(r["requires_human_review"] for r in records),
            }
        )
        go("Next Best Action")
    if records:
        import pandas as pd
        st.bar_chart(pd.Series([r["recommended_action"] for r in records]).value_counts(),horizontal=True)
    st.subheader("Processing history")
    st.dataframe(s["log"], hide_index=True)
