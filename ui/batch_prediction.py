import streamlit as st
from src.batch_predict import batch
from .upload import pick
from .sidebar import go
from src.orchestrator import save_records


def show(s):
    m = s.get("model")
    if not m:
        go("AutoML Laboratory")
        return
    st.info(
        "Uses the fitted pipeline without retraining. New results replace the active review queue. Export earlier results first."
    )
    if m["config"]["objective"] == "Next event":
        st.write(
            "Supply complete event histories including the latest observation per entity."
        )
        st.json(m["config"])
    else:
        st.json(m["roles"])
    result = pick("batch")
    force = st.checkbox("Route every result to review")
    allow = st.checkbox("Allow partial inputs with imputation and review")
    if result and st.button("Score batch", type="primary"):
        _, d = result
        x, rows, notes = batch(
            m, d, s.get("rules"), s.get("threshold", 0.7), force, allow
        )
        save_records(s, x, rows, d.loc[x.index])
        st.success(f"{len(rows)} predictions")
        for note in notes:
            st.warning(note)
    if s.get("records"):
        go("Next Best Action")
