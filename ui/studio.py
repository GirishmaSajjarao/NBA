import os, json, sys, subprocess, tempfile, time
from pathlib import Path
import streamlit as st
import pandas as pd
from src import vault
from src.intelligence import document, search, sources, drift, sensitivity, answer
from src.recommendation_engine import recommend
from src.utils import now
from .sidebar import go

def open_session():
    session=st.session_state
    if "project" not in session:
        rows=vault.catalog()
        session.workspace=rows[0]["workspace"] if rows else "Default"
        session.project=vault.restore(session.workspace,rows[0]["version"]) if rows else {}
        session.fingerprint=signature(session.project)
    st.sidebar.caption("Project  /  "+session.workspace)
    return session.project

def signature(s):
    return repr((s.get("dataset_id"),s.get("log"),s.get("cfg"),s.get("candidate",{}).get("version"),
                 s.get("model",{}).get("version"),s.get("rules"),s.get("reviews"),s.get("threshold"),
                 len(s.get("docs",[])),len(s.get("chat",[])),len(s.get("runs",[])),len(s.get("qa",[])),
                 s.get("audit"),list(s.get("eda",{})),list(s.get("nlp",{})),s.get("policies"),s.get("policy_config"),s.get("sample")))

def checkpoint(s):
    ss=st.session_state
    token=signature(s)
    if token!=ss.fingerprint and s:
        s.pop("snapshot",None)
        vault.save(ss.workspace,s)
        ss.fingerprint=token

def switch(name,state):
    st.session_state.clear()
    st.session_state.update(workspace=name,project=state,fingerprint=signature(state))
    st.rerun()

def projects(s):
    st.caption("Single trusted operator. Restoring a checkpoint creates a new revision, including its data and model.")
    name=st.text_input("New workspace",max_chars=60).strip()
    if st.button("Create workspace") and name:
        if vault.catalog(name):
            raise ValueError("Choose an unused workspace name")
        vault.save(name,{})
        switch(name,{})
    rows=vault.catalog()
    if not rows:
        go("Upload Dataset")
        return
    name=st.selectbox("Workspace",list(dict.fromkeys(r["workspace"] for r in rows)))
    versions=vault.catalog(name)
    st.dataframe(versions)
    index=st.selectbox("Revision",[r["version"] for r in versions])
    if st.button("Restore selected revision"):
        state=vault.restore(name,index)
        vault.save(name,state)
        switch(name,state)
    if st.button("Save checkpoint"):
        vault.save(st.session_state.workspace,s)
        st.rerun()

def knowledge(s):
    f=st.file_uploader("Policy or procedure",type=["txt","docx","pdf"])
    if f and st.button("Index document"):
        parts=document(f.name,f.getvalue())
        if len(parts)+len(s.get("docs",[]))>3000:
            raise ValueError("Limit of 3000 document chunks per dataset")
        s.setdefault("docs",[]).extend(parts)
    items=sources(s)
    st.caption(f"{len(items)} passages · TF-IDF and latent semantic analysis for larger collections. Similarity is not confidence.")
    filt=st.text_input("Filter source names")
    query=st.text_input("Search documents and remarks")
    if query:
        hits=search([(n,t) for n,t in items if filt.casefold() in n.casefold()],query)
        if not hits:
            st.info("Insufficient matching evidence")
        for h in hits:
            with st.container(border=True):
                st.caption(f"{h['source']} · {h['similarity']:.3f}")
                st.text(h["excerpt"])

def choose(s):
    m=s.get("model")
    if not m:
        go("AutoML Laboratory")
        return None,None
    x=s.get("inputs",m["pending"])
    if x.empty:
        x=m["holdout"]
    i=st.selectbox("Source index",x.index.tolist())
    return m,x.loc[[i]].copy()

def explain(s):
    m,x=choose(s)
    if not m:
        return
    st.caption("Local sensitivity · original minus replacement score for the predicted class, class agreement or regression output. Associations only.")
    st.dataframe(x)
    st.write("Prediction",str(m["pipe"].predict(x)[0]))
    table=sensitivity(m,x)
    st.bar_chart(table.set_index("field").delta,horizontal=True)
    st.dataframe(table)
    if st.button("Compute holdout permutation importance"):
        from sklearn.inspection import permutation_importance
        y=m["actual"].iloc[:500]
        res=permutation_importance(m["pipe"],m["holdout"].iloc[:500],y,scoring="f1_macro" if hasattr(m["pipe"],"classes_") else "neg_mean_absolute_error",n_repeats=3,random_state=42)
        st.dataframe(pd.DataFrame(dict(field=m["holdout"].columns,mean=res.importances_mean,spread=res.importances_std)))
    actual=m["actual"]
    pred=m["pipe"].predict(m["holdout"])
    errors=pd.DataFrame(dict(observed=actual,forecast=pred))
    if hasattr(m["pipe"],"classes_"):
        errors=errors[errors.observed!=errors.forecast]
    else:
        errors["absolute_error"]=(actual-pred).abs()
        errors=errors.sort_values("absolute_error",ascending=False)
    st.write("Holdout errors",errors)

def simulator(s):
    m,x=choose(s)
    if not m:
        return
    st.info("Model scenario only. Changes do not establish causal effects.")
    z=x.copy()
    for c,r in m["roles"].items():
        if r=="numeric" and pd.notna(x[c].iloc[0]):
            z[c]=st.number_input(c,value=float(x[c].iloc[0]))
        if r in ("category","boolean"):
            z[c]=st.selectbox(c,pd.concat([x[c],m["reference"][c]]).drop_duplicates().tolist()[:200])
    for col,title,frame in zip(st.columns(2),["Observed","Scenario"],[x,z]):
        with col:
            st.subheader(title)
            from src.policy import apply
            records=recommend(frame,m,s.get("rules"),s.get("threshold",.7))
            apply(s,frame,records)
            st.json(records[0])
            st.dataframe(sensitivity(m,frame))

def registry(s):
    rows=vault.catalog(st.session_state.workspace)
    versions={}
    for row in rows:
        if row["model_id"]:
            versions.setdefault(row["model_id"],row)
    if versions:
        st.dataframe(list(versions.values()))
        key=st.selectbox("Compare or roll back",list(versions))
        previous=vault.restore(st.session_state.workspace,versions[key]["version"])
        m=previous["model"]
        st.json(dict(config=m["config"],trained=m["trained"],seconds=m["seconds"],parameters=str(m["pipe"][-1].get_params()),split=m["split"],test=m["metrics"]))
        st.dataframe(m["comparison"])
        if st.button("Restore this model and matching workspace revision"):
            vault.save(st.session_state.workspace,previous)
            switch(st.session_state.workspace,previous)
    else:
        go("AutoML Laboratory")
    if "inputs" in s and "model" in s:
        st.subheader("Training versus scored inputs")
        st.dataframe(drift(s["model"]["reference"],s["inputs"]))
        df=pd.DataFrame(s["records"])
        st.bar_chart(df.ml_predicted_action.value_counts())
        st.dataframe(df.ml_confidence.describe())
        reviewed={a["record_id"]:a["outcome"] for a in s.get("reviews",[]) if a.get("outcome")}
        if reviewed:
            observed=df.record_id.map(reviewed)
            valid=observed.notna()
            if s["model"]["config"]["objective"]=="Regression":
                errors=(pd.to_numeric(observed,errors="coerce")-pd.to_numeric(df.ml_predicted_action)).abs().dropna()
                st.write("Reviewed MAE",errors.mean(),"valid labels",len(errors))
            else:
                st.write("Reviewed exact match",float((df.ml_predicted_action[valid]==observed[valid]).mean()),"labels",len(reviewed))
            st.caption("Reviewed samples may be biased. Investigate drift before approving retraining.")
    if len(rows)>1:
        i=st.selectbox("Compare raw data with revision",[r["version"] for r in rows if r["dataset_id"]])
        if i:
            st.dataframe(drift(vault.restore(st.session_state.workspace,i)["raw"],s["raw"]))

def copilot(s):
    st.caption("Local extractive answers · ask about missing columns, models, features, review flags, a record ID or document terms.")
    for q,a in s.get("chat",[]):
        st.chat_message("user").text(q)
        st.chat_message("assistant").text(a)
    if q:=st.chat_input("Ask about this dataset",max_chars=500):
        s.setdefault("chat",[]).append((q,answer(s,q)))
        checkpoint(s)
        st.rerun()

def qa(s):
    import xml.etree.ElementTree as ET
    suite=st.selectbox("Restricted suite",["All","loader","automl","features","recommendations","studio","app"])
    if st.button("Run tests"):
        with tempfile.TemporaryDirectory() as root,st.spinner("Running isolated pytest suite"):
            path=Path(root)/"results.xml"
            cmd=[sys.executable,"-m","pytest","tests","-q",f"--junitxml={path}"]
            if suite!="All":
                cmd.extend(["-k",suite])
            result=subprocess.run(cmd,timeout=300,capture_output=True,env=dict(os.environ,NEXTGEN_HOME=root))
            if not path.exists():
                raise ValueError(result.stderr.decode(errors="replace")[-400:])
            xml=ET.parse(path)
            cases=[dict(test=c.get("name"),duration=c.get("time"),status=c[0].tag if len(c) else "passed",
                        reason=c[0].get("message","")[:500] if len(c) else "") for c in xml.iter("testcase")]
            s.setdefault("qa",[]).append(dict(at=now(),suite=suite,exit_code=result.returncode,cases=cases))
    for run in reversed(s.get("qa",[])):
        with st.expander(run["at"]+" / "+run["suite"],expanded=run is s["qa"][-1]):
            df=pd.DataFrame(run["cases"])
            st.write("Exit code",run["exit_code"])
            if not df.empty:
                st.write(len(df),"cases",df.status.value_counts().to_dict(),f"{100*(df.status=='passed').mean():.1f}% passed")
                st.dataframe(df)
                st.download_button("JSON",json.dumps(run),"tests.json",key=run["at"])

def agents(s):
    from src.agents import execute
    q=st.text_input("Optional retrieval goal")
    st.caption("Local policy agents · read-only analysis · up to 9 tasks, one retry per task")
    if st.button("Run investigation"):
        bar=st.progress(0.)
        s.setdefault("runs",[]).append(execute(s,q,lambda i,n:bar.progress(i/9,text=n)))
        bar.progress(1.)
    for run in reversed(s.get("runs",[])):
        st.caption(run["id"])
        st.dataframe(pd.DataFrame(run["trace"]).drop(columns="evidence",errors="ignore"),key=run["id"])
        st.json(json.loads(json.dumps(run["trace"],default=str)),expanded=False)

views=[projects,knowledge,explain,agents,simulator,registry,qa,copilot]
