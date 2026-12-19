import streamlit as st

PAGES = [
    "Overview",
    "Upload Dataset",
    "Data Discovery",
    "Data Cleaning",
    "Exploratory Analysis",
    "Feature Engineering",
    "NLP Intelligence",
    "Target Discovery",
    "AutoML Laboratory",
    "Model Evaluation",
    "Next Best Action",
    "Batch Prediction",
    "Human Review",
    "Reports & Downloads",
    "Settings",
    "Project Workspaces",
    "Knowledge Base",
    "Explainable AI",
    "AI Agent Studio",
    "Decision Simulator",
    "Model Registry",
    "Quality Assurance Lab",
    "Copilot",
]


def nav():
    with st.sidebar:
        st.markdown("### :violet[◈] NEXTGEN AI 2.0")
        st.caption("DECISION INTELLIGENCE")
        q = st.text_input("Find a page", placeholder="Search navigation")
        if q:
            for page in PAGES:
                if q.casefold() in page.casefold():
                    st.button(page, on_click=jump, args=[page])
        p = st.radio("Workspace", PAGES, label_visibility="collapsed", key="nav")
        st.caption("Local processing · Single-user storage")
    return p


def jump(name):
    st.session_state.nav = name


def go(page):
    st.button("Open " + page + " →", on_click=jump, args=[page], type="primary")
