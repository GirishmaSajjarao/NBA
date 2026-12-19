import streamlit as st
from src.feature_engineering import Derive


def show(s):
    st.write(
        "Each f-number follows the selected field order, starting at f0. Numeric values gain signed logs. Dates are opt-in. Text gains lengths, word counts and training-only TF-IDF."
    )
    cfg = s.get("cfg", {})
    roles = cfg.get("roles") or {
        c: r
        for c, r in s["profile"].role.items()
        if r in ("numeric", "boolean", "category", "text")
    }
    st.write(roles)
    st.dataframe(Derive(roles).transform(s["raw"].head(25)))
    st.caption(
        "Confirm the final feature list and optional quantile bins in Target Discovery. Next-event models use a dedicated causal history table."
    )
