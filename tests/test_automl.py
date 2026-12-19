import pytest, pandas as pd
from src.automl import train, split
from src.batch_predict import batch
from src.recommendation_engine import recommend


def test_class(fitted, data):
    assert len(fitted["comparison"]) >= 6 and "macro_F1" in fitted["metrics"]
    assert sum(map(sum, fitted["metrics"]["confusion"])) == fitted["split"]["test"]
    g = data["G"].assign(extra=0)
    x, rows, notes = batch(fitted, g)
    assert notes and rows[0]["requires_human_review"] and len(rows) == 2
    with pytest.raises(ValueError):
        batch(fitted, g.drop(columns="signal"))
    with pytest.raises(ValueError):
        batch(fitted, g.assign(signal="bad"))
    assert batch(fitted, g.drop(columns="zone"), allow=True)[1][1][
        "requires_human_review"
    ]


def test_regression(data, cfg):
    m = train(data["B"], dict(cfg, objective="Regression"))
    assert (
        m["metrics"]["MAE"] >= 0
        and recommend(m["pending"], m)[0]["ml_confidence"] is None
    )


def test_text(data, cfg):
    m = train(data["C"], dict(cfg, roles={"narrative": "text"}))
    assert recommend(m["pending"], m, texts=["narrative"])[0]["supporting_keywords"]


@pytest.mark.parametrize("key", ["H", "I"])
def test_invalid(key, data, cfg):
    with pytest.raises(ValueError):
        train(data[key], cfg)


def test_group():
    g = pd.Series([i // 4 for i in range(80)])
    a, b = split(g, g)
    assert set(g.iloc[a]).isdisjoint(g.iloc[b])
