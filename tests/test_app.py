from streamlit.testing.v1 import AppTest


def test_workflow():
    a = AppTest.from_file("../app.py", default_timeout=90).run()

    def check():
        assert not a.exception and not a.error, (
            [x.message for x in a.exception],
            [x.value for x in a.error],
        )

    def page(p):
        a.sidebar.radio[0].set_value(p).run()
        check()

    def click(name):
        next(b for b in a.button if b.label.startswith(name)).click().run()
        check()

    check()
    page("Upload Dataset")
    a.selectbox[0].select("A_classification.csv").run()
    check()
    click("Import dataset")
    for p in [
        "Overview",
        "Data Discovery",
        "Data Cleaning",
        "Exploratory Analysis",
        "Feature Engineering",
        "NLP Intelligence",
        "Target Discovery",
    ]:
        page(p)
    a.selectbox[0].select("Classification").run()
    check()
    click("Confirm objective")
    page("AutoML Laboratory")
    click("Compare models")
    click("Activate candidate")
    page("Model Evaluation")
    page("Next Best Action")
    click("Generate for")
    page("Batch Prediction")
    a.selectbox[0].select("G_unseen.csv").run()
    check()
    click("Score batch")
    page("Next Best Action")
    page("Human Review")
    click("Save review")
    page("Reports & Downloads")
    click("Prepare snapshot")
    s = a.session_state["project"]
    assert s["snapshot"] and len(s["records"]) == 2 and len(s["reviews"]) == 1
    page("Settings")


def test_sequence_ui():
    a = AppTest.from_file("../app.py", default_timeout=90).run()

    def page(p):
        a.sidebar.radio[0].set_value(p).run()
        assert not a.error and not a.exception

    def click(label):
        next(b for b in a.button if b.label.startswith(label)).click().run()
        assert not a.error and not a.exception

    page("Upload Dataset")
    a.selectbox[0].select("D_history.csv").run()
    click("Import dataset")
    page("Target Discovery")
    a.selectbox[0].select("Next event").run()
    a.selectbox[1].select("event").run()
    a.selectbox[2].select("entity_id").run()
    a.selectbox[3].select("observed").run()
    click("Confirm objective")
    page("AutoML Laboratory")
    click("Compare models")
    click("Activate candidate")
    page("Next Best Action")
    click("Generate for")
    assert len(a.session_state["project"]["records"]) == 6
