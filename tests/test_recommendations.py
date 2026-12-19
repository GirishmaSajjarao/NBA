from src.genai_recommender import explain
from src.recommendation_engine import recommend


def test_local(data, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r = recommend(data["F"])[0]
    assert r["requires_human_review"] and r["ml_confidence"] is None
    assert explain(r, True).startswith("Local")

    class Bad:
        n = 0

        def generate(self, payload):
            self.n += 1
            assert "record_id" not in payload
            return "invalid"

    b = Bad()
    explain(r, False, b)
    assert b.n == 0
    assert "Local" in explain(r, True, b) and b.n == 2


def test_rules(fitted):
    x = fitted["pending"]
    r = recommend(x, fitted)[0]
    p = r["ml_predicted_action"]
    assert r["requires_human_review"]
    assert (
        recommend(x, fitted, {p: ("Check", "Measure")})[0]["recommended_action"]
        == "Check"
    )


def test_provider_valid(data):
    class Provider:
        def generate(self, payload):
            return '{"explanation":"No outcome has been confirmed."}'

    r = recommend(data["F"].head(1))[0]
    assert explain(r, True, Provider()).startswith("AI draft")
