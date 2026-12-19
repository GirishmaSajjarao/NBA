import streamlit as st
from src.discovery import ROLES
from src.orchestrator import ingest
from .sidebar import go


def show(s):
    st.caption(
        "Confidence is a heuristic. Review identifiers, sensitive fields and dates before training. Changing roles resets dependent stages."
    )
    p = s["profile"]
    a = st.data_editor(
        p.reset_index(),
        disabled=["field"] + [c for c in p if c != "role"],
        column_config={
            "role": st.column_config.SelectboxColumn(options=ROLES, required=True)
        },
        hide_index=True,
    )
    if (p.role == "identifier").any():
        st.info(
            "Repeated identifier candidates may represent entities. Use grouped validation for repeated entities."
        )
    if st.button("Confirm roles"):
        ingest(s, s["name"], s["raw"], dict(zip(a.field, a.role)))
        st.success("Roles updated")
    go("Data Cleaning")
