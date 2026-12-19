import streamlit as st
from src.exporter import bundle
from io import BytesIO
from zipfile import ZipFile


def show(s):
    st.info(
        "The export contains private data and may include a fitted model. Store it securely. Generate a fresh snapshot after each change."
    )
    if st.button("Prepare snapshot", type="primary"):
        with st.spinner("Building reports and manifest…"):
            s["snapshot"] = bundle(s)
    if "snapshot" in s:
        b = s["snapshot"]
        st.download_button(
            "Download execution ZIP", b, "NEXTGEN_run.zip", "application/zip"
        )
        with ZipFile(BytesIO(b)) as z:
            import json

            for error in json.loads(z.read("manifest.json"))["errors"]:
                st.warning(error)
            file = st.selectbox("Individual artifact", z.namelist())
            st.download_button("Download selected file", z.read(file), file)
