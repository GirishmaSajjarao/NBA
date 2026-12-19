import streamlit as st, plotly.express as px
from src.nlp_keywords import keywords, normalize


def show(s):
    d = s["data"]
    cols = st.multiselect(
        "Confirm text fields", list(d), [c for c in d if s["profile"].role[c] == "text"]
    )
    if st.button("Extract terms", type="primary"):
        s["nlp"] = {c: keywords(d[c].head(s.get("sample", 5000))) for c in cols}
    if cols and st.button("Cluster remarks"):
        from sklearn.cluster import KMeans
        from src.nlp_keywords import vector
        x=d[cols[0]].dropna().astype(str).head(3000)
        if x.nunique()<3:
            raise ValueError("Use at least three distinct remarks")
        v=vector()
        mat=v.fit_transform(x)
        k=KMeans(n_clusters=min(6,x.nunique()),random_state=42,n_init=5).fit(mat)
        for label,center in enumerate(k.cluster_centers_):
            st.write(", ".join(v.get_feature_names_out()[center.argsort()[-5:][::-1]]))
            st.dataframe(x[k.labels_==label].head(8))
    for c, t in s.get("nlp", {}).items():
        st.subheader(c)
        if t.empty:
            st.warning("No useful vocabulary. Check language and text fields.")
            continue
        st.caption(
            "Ranked by mean TF-IDF. Inspect phrases in context before interpreting intent."
        )
        st.plotly_chart(
            px.bar(t.head(16), x="phrase", y="count", color="documents"),
            key="chart" + c,
        )
        import os

        if os.getenv("NEXTGEN_EXTRAS") == "1":
            try:
                from streamlit_option_menu import option_menu
            except ImportError:
                st.caption("Standard keyword table")
            else:
                mode = option_menu(
                    None,
                    ["All terms", "Phrases"],
                    icons=["type", "quote"],
                    orientation="horizontal",
                    key="terms" + c,
                )
                if mode == "Phrases":
                    t = t[t.phrase.str.contains(" ")]
                    if t.empty:
                        st.info("No repeated word combinations in the vocabulary.")
                        continue
        st.dataframe(t, hide_index=True)
        repeated = t[(t.documents > 1) & t.phrase.str.contains(" ")]
        if len(repeated):
            st.write("Recurring expressions · confirm whether they describe actions")
            st.dataframe(repeated.head(12), hide_index=True)
        term = st.selectbox("Inspect expression", t.phrase, key="term" + c)
        x = d[c].dropna().astype(str).head(s.get("sample", 5000))
        st.dataframe(
            x[
                (" " + x.map(normalize) + " ").str.contains(
                    " " + term + " ", regex=False
                )
            ].head(10)
        )
        if st.checkbox(
            "These are English opinions · inspect VADER sentiment", key="sentiment" + c
        ):
            try:
                from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
            except ImportError:
                st.info("Install requirements-optional.txt for VADER.")
            else:
                analyzer = SentimentIntensityAnalyzer()
                scores = x.map(
                    lambda v: analyzer.polarity_scores(v)["compound"]
                ).rename("compound")
                st.caption(
                    "Exploratory sentiment only. Check against labeled examples before using sentiment to make decisions."
                )
                st.bar_chart(scores.round(1).value_counts().sort_index())
                st.download_button(
                    "Save sentiment scores",
                    scores.to_csv(),
                    "sentiment.csv",
                    key="save" + c,
                )
