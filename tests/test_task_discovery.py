import pandas as pd
import secrets
from fastapi.testclient import TestClient
from api import app

from src.discovery import discover
from src.target_detection import candidates
from src.task_discovery import discover_tasks


def test_task_discovery_uses_evidence_and_target_candidates():
    data = pd.DataFrame({
        "customer_id": ["a", "a", "b", "b", "c", "c"] * 6,
        "event_time": pd.date_range("2026-01-01", periods=36, freq="D"),
        "amount": [10 + i for i in range(36)],
        "remarks": [f"payment review narrative for account case {i} was delayed" for i in range(36)],
        "status": ["late", "on_time", "late"] * 12,
    })
    profile = discover(data)
    targets = candidates(data, profile)
    tasks = discover_tasks(data, profile, targets)
    ids = {task["task_id"] for task in tasks}
    assert "forecasting" in ids
    assert "text_intelligence" in ids
    assert "next_step" in ids
    assert all(task["reason"] and task["evidence"] for task in tasks)


def test_task_discovery_explains_missing_requirements():
    data = pd.DataFrame({"name": ["a", "b", "c"], "remarks": ["one", "two", "three"]})
    profile = discover(data)
    tasks = discover_tasks(data, profile, candidates(data, profile))
    forecasting = next(task for task in tasks if task["task_id"] == "forecasting")
    assert forecasting["eligible"] is False
    assert forecasting["blockers"]
    assert forecasting["status"] == "not_suitable"


def test_task_and_dataset_exports():
    client = TestClient(app)
    credentials = {"name": "exports-" + secrets.token_hex(4), "password": secrets.token_urlsafe(18)}
    assert client.post("/auth/register", json=credentials).status_code == 200
    assert client.post("/auth/login", json=credentials).status_code == 200
    imported = client.post("/import", data={"workspace": "exports", "sample": "demo_sales.csv"})
    assert imported.status_code == 200, imported.text
    query = {"workspace": "exports", "version": imported.json()["version"]}
    view = client.post("/project", json=query)
    assert view.status_code == 200 and view.json()["tasks"]
    forecasting = next(task for task in view.json()["tasks"] if task["task_id"] == "forecasting")
    assert forecasting["trainable"] is True and forecasting["suggested_config"]["objective"] == "Regression"

    raw = client.post("/report?kind=raw", json=query)
    cleaned = client.post("/report?kind=cleaned", json=query)
    tasks = client.post("/report?kind=tasks", json=query)
    assert raw.status_code == cleaned.status_code == tasks.status_code == 200
    assert raw.headers["content-type"].startswith("text/csv")
    assert cleaned.content.startswith(b"\xef\xbb\xbf")
    assert tasks.headers["content-type"].startswith("application/json")
    assert any(item["task_id"] == "text_intelligence" for item in tasks.json())

    unsupervised = client.post("/train-task", json={**query, "task_id": "anomaly_detection", "approved": True})
    assert unsupervised.status_code == 200, unsupervised.text
    assert unsupervised.json()["output"]["algorithm"] == "IsolationForest"

    nlp = client.post("/run", json={**query, "op": "nlp", "text": "remarks"})
    assert nlp.status_code == 200 and nlp.json()["artifact"] == "nlp"
    saved_query = {"workspace": "exports", "version": nlp.json()["version"]}
    saved = client.post("/project", json=saved_query)
    assert saved.status_code == 200 and "nlp" in saved.json()["artifacts"]
    artifact = client.post("/report?kind=artifact&stage=nlp", json=saved_query)
    assert artifact.status_code == 200 and artifact.json()["status"] == "complete"
