import streamlit as st
from ui import (
    theme,
    sidebar,
    overview,
    upload,
    discovery,
    cleaning,
    eda,
    feature_engineering,
    nlp,
    automl,
    recommendations,
    batch_prediction,
    human_review,
    reports,
)
from src.recovery import failure

st.set_page_config(page_title="NEXTGEN AI 2.0", page_icon="◈", layout="wide")
theme.theme()
theme.optional_style()
from ui import studio
s = studio.open_session()
p = sidebar.nav()


def settings(s):
    s["threshold"] = st.slider(
        "Minimum model probability before mandatory review",
        0.0,
        1.0,
        s.get("threshold", 0.7),
    )
    s["sample"] = st.number_input(
        "Exploration sample size", 100, 50000, s.get("sample", 5000), 100
    )
    s["external"] = st.checkbox(
        "Allow external explanation requests for individual records",
        value=s.get("external", False),
    )
    st.caption(
        "Local-only by default. Each external request requires separate consent. Importing a dataset resets sharing. Set GEMINI_API_KEY outside the app."
    )
    if st.button("Reset current view (keeps checkpoints)"):
        from src.vault import save
        s.clear()
        save(st.session_state.workspace,s)
        st.rerun()


views = [
    overview.show,
    upload.show,
    discovery.show,
    cleaning.show,
    eda.show,
    feature_engineering.show,
    nlp.show,
    automl.target,
    automl.show,
    automl.evaluation,
    recommendations.show,
    batch_prediction.show,
    human_review.show,
    reports.show,
    settings,
    *studio.views,
]
i = sidebar.PAGES.index(p)
if i:
    st.markdown(
        f'<div class="eyebrow">NEXTGEN AI &nbsp; / &nbsp; {i+1:02d}</div>',
        unsafe_allow_html=True,
    )
    st.title(p)
try:
    if i not in [0, 1, 14, 15, 21] and "raw" not in s:
        st.info("Start with a CSV, workbook or built-in example.")
        sidebar.go("Upload Dataset")
    else:
        views[i](s)
    studio.checkpoint(s)
except Exception as e:
    failure(s, p, e)
    st.error(f"{type(e).__name__} · {str(e)[:300]}")
    st.info(
        "Previous successful outputs remain available. Correct the inputs and retry."
    )
    if st.button("Retry stage"):
        st.rerun()
