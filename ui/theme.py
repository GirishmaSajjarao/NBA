import streamlit as st


def theme():
    st.markdown(
        """<style>
 .block-container{max-width:1480px;padding:3.8rem 4% 4rem}
 [data-testid=stSidebar]{background:white;border-right:1px solid #e4eaf6}
 [data-testid=stSidebar] [data-testid=stRadio] label{border-radius:9px;padding:5px 10px;width:100%;margin:0}
 [data-testid=stSidebar] label:has(input:checked){background:#efedff;color:#5336cb;font-weight:700}
 [data-testid=stSidebar] label:hover{background:#f3f6ff}
 [data-testid=stMetric], [data-testid=stVerticalBlockBorderWrapper]{background:white;border-radius:16px;border:1px solid #e2e7f4;padding:16px;box-shadow:0 5px 22px #1f336306}
 [data-testid=stMetricValue]{color:#283f98;font-weight:650}
 h1,h2,h3{letter-spacing:-.035em}
 .hero{background:radial-gradient(circle at 90% 0%,#7766ff,transparent 53%),linear-gradient(120deg,#122348,#343b99);padding:30px;border-radius:20px;color:white;margin-bottom:14px}
 .hero h2{color:white;font-size:clamp(24px,3vw,38px);padding:8px 0}
 .eyebrow{font-weight:750;letter-spacing:.14em;font-size:11px;color:#6750dc}
 .hero .eyebrow{color:#bbe2ff}
 button{border-radius:10px!important}
 </style>""",
        unsafe_allow_html=True,
    )


def metrics(items):
    for col, (label, value) in zip(st.columns(len(items)), items.items()):
        col.metric(label, value)


def optional_style():
    import os

    if os.getenv("NEXTGEN_EXTRAS") == "1":
        try:
            from streamlit_extras.stylable_container import stylable_container
        except ImportError:
            return
        with stylable_container(
            key="session_badge",
            css_styles="{border-left:3px solid #6043dc;padding-left:12px;}",
        ):
            st.caption("Session workspace · Export a snapshot to retain results")
