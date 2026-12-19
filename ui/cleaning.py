import streamlit as st
from src.cleaning import clean
from .sidebar import go


def show(s):
    st.info(
        "Cleaning starts from the original file. Exploration uses the cleaned view. Training uses original rows with imputation learned inside each fold. Never fill target labels."
    )
    a, b = st.columns(2)
    method = a.selectbox(
        "Fill missing values",
        ["Leave", "Mean", "Median", "Mode", "Constant", "ffill", "bfill", "KNN"],
    )
    value = a.text_input("Constant", "0")
    out = b.selectbox("Outlier detector", ["IQR", "Z-score", "MAD"])
    k = b.number_input("Multiplier", 0.1, 20.0, 1.5 if out == "IQR" else 3.0)
    case = a.checkbox("Case-fold categories")
    dup = a.checkbox("Remove exact duplicates")
    empty = b.checkbox("Remove empty fields", True)
    clip = b.checkbox("Clip flagged numbers")
    from src.profiling import profile
    import plotly.express as px
    st.write("Original",profile(s["raw"]))
    with st.expander("Missing cells - first 200 rows and 50 fields"):
        st.plotly_chart(px.imshow(s["raw"].iloc[:200,:50].isna().astype(int),aspect="auto"))
    if st.button("Find multivariate anomalies"):
        from sklearn.ensemble import IsolationForest
        import pandas as pd
        data=s["raw"].select_dtypes(include="number").iloc[:10000].dropna(axis=1,how="all")
        if data.empty or len(data)<10:
            st.info("Supply at least ten rows with numeric features.")
        else:
            data=data.fillna(data.median())
            scores=IsolationForest(random_state=42,n_estimators=80).fit(data).decision_function(data)
            st.caption("First 10,000 rows. Negative scores indicate potential anomalies. Check identifiers before interpretation.")
            st.dataframe(data.assign(anomaly_score=scores).sort_values("anomaly_score").head(50))
    if st.button("Preview cleaning", type="primary"):
        d, audit = clean(
            s["raw"],
            s["profile"].role.to_dict(),
            method,
            out,
            clip,
            k,
            case,
            dup,
            empty,
            value,
        )
        s["preview"] = d,audit
    if "preview" in s:
        d,audit = s["preview"]
        st.write("Proposed",profile(d))
        st.dataframe(d.head(20))
        if st.button("Apply preview"):
            s.update(data=d, audit=audit)
            s.pop("preview")
            s.pop("eda",None)
            s.pop("nlp",None)
    if st.button("Undo to original"):
        s["data"]=s["raw"]
        s.pop("audit",None)
        s.pop("preview",None)
        s.pop("eda", None)
        s.pop("nlp", None)
    if "audit" in s:
        st.json(s["audit"])
        st.dataframe(s["data"].head(25))
    go("Exploratory Analysis")
