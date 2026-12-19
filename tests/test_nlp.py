import pandas as pd
from src.nlp_keywords import normalize, keywords


def test_not():
    assert normalize("message not received") != normalize("message received")
    assert (
        "not received" in keywords(pd.Series(["Message not received"])).phrase.tolist()
    )
    assert keywords(pd.Series(["the and"])).empty
