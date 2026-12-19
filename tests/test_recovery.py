from src.orchestrator import commit
from src.recovery import failure


def test_stages():
    s = {"raw": 1, "model": 2, "records": [1]}
    failure(s, "training", ValueError("bad"))
    assert s["model"] == 2 and s["log"]
    commit(s, "cfg", {})
    assert "model" not in s and "records" not in s and s["raw"] == 1
