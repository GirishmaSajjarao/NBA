import streamlit as st, pandas as pd, plotly.express as px
from src.eda import tables
from src.discovery import dates


def show(s):
    d = s["data"]
    p = s["profile"].role
    n = st.slider("Maximum sampled rows", 100, 50000, s.get("sample", 5000), 100)
    if n < len(d):
        d = d.sample(n, random_state=42).sort_index()
    s["eda"] = tables(d, p)
    a, b = st.columns(2)
    c = a.selectbox("Explore a field", d.columns)
    other = b.selectbox("Compare with", [None] + [k for k in d if k != c])
    x = d[c]
    r = p[c]
    if other:
        if r == "numeric" and p[other] == "numeric":
            fig = px.scatter(d, x=c, y=other, opacity=0.6)
        elif r == "numeric":
            fig = px.box(
                d[d[other].isin(d[other].value_counts().head(15).index)], x=other, y=c
            )
        elif r in ("date", "datetime") and p[other] == "numeric":
            fig = px.line(
                d.groupby(dates(x).dt.date)[other].mean().reset_index(), x=c, y=other
            )
        else:
            fig = px.imshow(
                pd.crosstab(
                    x.where(x.isin(x.value_counts().head(20).index)),
                    d[other].where(
                        d[other].isin(d[other].value_counts().head(20).index)
                    ),
                ),
                aspect="auto",
            )
    elif r == "numeric":
        fig = px.histogram(x=pd.to_numeric(x, errors="coerce"), marginal="box")
    elif r in ("date", "datetime"):
        fig = px.line(dates(x).dt.floor("D").value_counts().sort_index(), markers=True)
    elif r == "text":
        fig = px.histogram(x=x.astype("string").str.len())
    else:
        fig = px.bar(x.value_counts().head(20))
    st.plotly_chart(fig.update_layout(title=c, colorway=["#6650da", "#387afb"]))
    with st.expander("Inference and multivariate exploration"):
        from scipy import stats
        from sklearn.feature_selection import mutual_info_regression
        st.caption("Exploratory tests assume independent observations. No multiple-testing adjustment. Inspect sample sizes and distributions.")
        if r=="numeric":
            values=pd.to_numeric(x,errors="coerce").dropna()
            if len(values)>=8 and values.nunique()>1:
                st.write("Normality test",dict(n=len(values),p=float(stats.normaltest(values).pvalue)))
            if other and p[other]=="numeric":
                pair=d[[c,other]].apply(pd.to_numeric,errors="coerce").dropna()
                if len(pair)>=5 and pair.nunique().min()>1:
                    corr=stats.pearsonr(pair[c],pair[other])
                    st.write(dict(n=len(pair),pearson=float(corr.statistic),p=float(corr.pvalue),
                        mutual_information=float(mutual_info_regression(pair[[c]],pair[other],random_state=42)[0])))
            elif other and p[other] in ("boolean","category") and d[other].nunique()<=20:
                groups=[g for _,g in values.groupby(d[other]) if len(g)>=2]
                if len(groups)>=2:
                    result=stats.ttest_ind(*groups,equal_var=False) if len(groups)==2 else stats.f_oneway(*groups)
                    st.write("Welch t-test" if len(groups)==2 else "One-way ANOVA",dict(groups=len(groups),p=float(result.pvalue)))
                    st.plotly_chart(px.violin(d,x=other,y=c,box=True))
        elif other and d[other].nunique()<=30 and x.nunique()<=30:
            counts=pd.crosstab(x,d[other])
            if min(counts.shape)>=2:
                test=stats.chi2_contingency(counts)
                st.write("Chi-square",dict(p=float(test.pvalue),min_expected=float(test.expected_freq.min())))
        if "Correlation" in s["eda"] and st.checkbox("Show correlation matrix"):
            st.plotly_chart(px.imshow(s["eda"]["Correlation"].iloc[:40,:40],zmin=-1,zmax=1,color_continuous_scale="RdBu"))
    st.download_button("Save interactive chart", fig.to_html(), "exploration.html")
    key = st.selectbox("Summary table", list(s["eda"]))
    st.dataframe(s["eda"][key])
    st.caption(
        "Check relationships against when each field became available. Post-outcome information can inflate validation scores."
    )
