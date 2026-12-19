from src.exporter import bundle
from src.security import safe
from src.orchestrator import ingest, save_records
from src.recommendation_engine import recommend
from zipfile import ZipFile
import json, io, joblib


def test_zip(data, fitted, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "DONOTEXPORT")
    s = {}
    ingest(s, "sample", data["A"])
    s.update(model=fitted, cfg=fitted["config"])
    x = fitted["pending"]
    save_records(s, x, recommend(x, fitted), x)
    with ZipFile(io.BytesIO(bundle(s))) as z:
        assert not json.loads(z.read("manifest.json"))["errors"]
        assert all(b"DONOTEXPORT" not in z.read(n) for n in z.namelist())
        assert len(
            joblib.load(io.BytesIO(z.read("pipeline.joblib"))).predict(x)
        ) == len(x)
        assert "reports.xlsx" in z.namelist()
    assert safe(" =1+2").startswith("'")
