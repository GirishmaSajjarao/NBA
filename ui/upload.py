import streamlit as st
from pathlib import Path
from src.loader import load, detect, sheets
from src.security import validate
from src.orchestrator import ingest
from .sidebar import go
from config import MAX_MB


@st.cache_data(ttl=300, max_entries=3, show_spinner=False)
def sample(name):
    return (Path("sample_data") / name).read_bytes()


def pick(key):
    f = st.file_uploader(
        f"CSV, Excel, JSON or Parquet · up to {MAX_MB} MB", type=["csv", "xlsx", "xls", "json", "parquet"], key=key
    )
    if f:
        name, b = f.name, f.getvalue()
    else:
        name = st.selectbox(
            "Or explore a synthetic example",
            [None] + sorted(p.name for p in Path("sample_data").glob("*.*")),
            key=key + "demo",
        )
        if not name:
            return None
        b = sample(name)
    ext = validate(name, b)
    opts = {}
    if ext == "csv":
        enc, sep = detect(b)
        left, right = st.columns(2)
        opts["encoding"] = left.selectbox(
            "Encoding",
            list(dict.fromkeys([enc, "utf-8-sig", "cp1252", "latin1", "utf-16"])),
        )
        opts["sep"] = right.selectbox(
            "Delimiter",
            list(dict.fromkeys([sep, ",", ";", "|", "\t"])),
            format_func=repr,
        )
    elif ext in ("xlsx","xls"):
        dims = sheets(b)
        opts["sheet"] = st.selectbox(
            "Worksheet", list(dims), format_func=lambda k: f"{k} · {dims[k]}"
        )
        import pandas as pd, io

        if (dims[opts["sheet"]][1] or 0)>500:
            raise ValueError("Too many columns")
        peek = pd.read_excel(
            io.BytesIO(b), sheet_name=opts["sheet"], header=None, nrows=10
        )
        st.dataframe(peek.astype(str))
        opts["header"] = int(peek.notna().sum(axis=1).idxmax()) if not peek.empty else 0
    opts["header"] = (
        st.number_input(
            "Header row (starting at 1)", 1, 1000, opts.get("header", 0) + 1
        )
        - 1
    )
    d = load(name, b, **opts)
    st.dataframe(d.head(10))
    st.caption(f"{len(d):,} rows · {len(d.columns)} columns")
    return name, d


def show(s):
    result = pick("upload")
    if result and st.button("Import dataset", type="primary"):
        ingest(s, *result)
        st.success("Dataset validated and imported.")
    if "raw" in s:
        go("Data Discovery")
