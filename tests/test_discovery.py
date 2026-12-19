from src.discovery import discover
from src.eda import tables


def test_types(data):
    assert discover(data["C"]).role.narrative == "text"
    p = discover(data["D"])
    assert p.role.observed == "datetime"
    assert "1 gaps" in tables(data["D"], p.role)
    assert discover(data["A"], {"signal": "ignore"}).role.signal == "ignore"
