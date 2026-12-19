from streamlit.testing.v1 import AppTest

def test_studio_pages():
    a=AppTest.from_file("../app.py",default_timeout=120).run()
    def check():
        assert not a.error and not a.exception,([e.value for e in a.error],[e.message for e in a.exception])
    def page(p):
        a.sidebar.radio[0].set_value(p).run()
        check()
    def click(name):
        next(b for b in a.button if b.label.startswith(name)).click().run()
        check()
    page("Upload Dataset")
    a.selectbox[0].select("A_classification.csv").run()
    click("Import dataset")
    page("Data Cleaning")
    click("Preview cleaning")
    click("Apply preview")
    click("Undo to original")
    page("Target Discovery")
    a.selectbox[0].select("Classification").run()
    click("Confirm objective")
    page("AutoML Laboratory")
    click("Compare models")
    assert "model" not in a.session_state["project"]
    click("Activate candidate")
    page("Next Best Action")
    click("Generate for")
    click("Inspect local evidence")
    for title in ("Knowledge Base","Explainable AI","Decision Simulator","Model Registry","Copilot","Project Workspaces","Quality Assurance Lab","AI Agent Studio"):
        page(title)
    click("Run investigation")
    click("Run investigation")
    assert len(a.session_state["project"]["runs"])==2
    b=AppTest.from_file("../app.py",default_timeout=60).run()
    assert b.session_state["project"]["model"]["version"]==a.session_state["project"]["model"]["version"]
