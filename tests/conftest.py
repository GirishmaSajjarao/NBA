import pytest, pandas as pd
from pathlib import Path
from src.automl import train

@pytest.fixture(autouse=True)
def isolate(tmp_path,monkeypatch):
    monkeypatch.setenv("NEXTGEN_HOME",str(tmp_path))


@pytest.fixture(scope="session")
def data():
    return {p.name[0]: pd.read_csv(p) for p in Path("sample_data").glob("*.csv")}


@pytest.fixture(scope="session")
def cfg():
    return dict(
        target="outcome",
        objective="Classification",
        roles={"signal": "numeric", "zone": "category"},
    )


@pytest.fixture(scope="session")
def fitted(data, cfg):
    return train(data["A"], cfg)
