import streamlit as st
from src.utils import now
from .sidebar import go


def show(s):
    if not s.get("records"):
        go("Next Best Action")
        return
    options = {r["record_id"]: r for r in s["records"]}
    rid = st.selectbox(
        "Choose record",
        list(options),
        index=(
            list(options).index(s["selected_record"])
            if s.get("selected_record") in options
            else 0
        ),
    )
    r = options[rid]
    st.json(r)
    with st.form("review" + rid):
        status = st.radio("Decision", ["Approve", "Reject", "Edit"], horizontal=True)
        action = st.text_input("Edited action", r["recommended_action"])
        step = st.text_input("Edited next step", r["next_step"])
        taken = st.text_input("Actual action taken")
        outcome = st.text_input("Observed outcome")
        comment = st.text_area("Reviewer comments")
        if st.form_submit_button("Save review"):
            if status == "Edit" and not (action.strip() and step.strip()):
                raise ValueError("Provide action and next step")
            s["reviews"].append(
                dict(
                    record_id=rid,
                    status=status,
                    action=(
                        action
                        if status == "Edit"
                        else r["recommended_action"] if status == "Approve" else ""
                    ),
                    step=(
                        step
                        if status == "Edit"
                        else r["next_step"] if status == "Approve" else ""
                    ),
                    taken=taken, outcome=outcome, workflow_id=r.get("workflow_id"),
                    comment=comment,
                    at=now(),
                )
            )
            st.success("Review recorded separately from prediction.")
    if s["reviews"]:
        st.dataframe(s["reviews"])
        m=s.get("model")
        if m and m["config"]["objective"]!="Next event":
            import pandas as pd
            reviewed={a["record_id"]:a["outcome"] for a in s["reviews"] if a.get("outcome")}
            candidate=s["inputs"].copy()
            candidate[m["config"]["target"]]=[reviewed.get(key) for key in options]
            from src.exporter import secure
            st.download_button("Export candidate labels for manual validation",secure(candidate.dropna(subset=[m["config"]["target"]])).to_csv(index=False),"candidates.csv")
    go("Reports & Downloads")
