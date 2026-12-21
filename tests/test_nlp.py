import pandas as pd
from src.nlp_keywords import normalize, keywords, sentiment, text_insights


def test_not():
    assert normalize("message not received") != normalize("message received")
    assert (
        "not received" in keywords(pd.Series(["Message not received"])).phrase.tolist()
    )
    assert keywords(pd.Series(["the and"])).empty


def test_sentiment_preserves_negation_scope():
    positive = sentiment("The claim was approved and resolved")
    negative = sentiment("The claim was not approved")
    assert positive["label"] == "positive"
    assert negative["label"] == "negative"
    assert negative["negations"] == 1


def test_text_insights_has_transparent_sections():
    result = text_insights(pd.Series(["Good outcome", "not good", None]))
    assert set(result) == {"terms", "sentiment", "samples"}
    assert result["sentiment"]["rows"] == 3
    assert result["sentiment"]["non_empty"] == 2
