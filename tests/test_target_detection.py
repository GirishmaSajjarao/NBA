from src.discovery import discover
from src.target_detection import candidates


def test_targets(data):
    assert candidates(data["F"], discover(data["F"])).empty
    assert candidates(data["A"], discover(data["A"])).iloc[0].field == "outcome"
