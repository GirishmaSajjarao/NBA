import re
import pandas as pd, numpy as np
from sklearn.feature_extraction.text import (
    ENGLISH_STOP_WORDS,
    CountVectorizer,
    TfidfVectorizer,
)
from functools import lru_cache

STOP = ENGLISH_STOP_WORDS - set(
    "no not never none cannot neither nor without nothing nowhere against except".split()
)

# Small, deterministic lexicons keep the local NLP path useful when no hosted
# model is configured. The terms are deliberately conservative. They provide
# transparent signals rather than pretending to be a general sentiment model.
POSITIVE = {
    "accept",
    "accepted",
    "approve",
    "approved",
    "benefit",
    "better",
    "complete",
    "completed",
    "excellent",
    "good",
    "happy",
    "improve",
    "improved",
    "positive",
    "resolved",
    "satisfied",
    "success",
    "successful",
    "thank",
    "thanks",
    "useful",
    "yes",
}
NEGATIVE = {
    "bad",
    "delay",
    "delayed",
    "deny",
    "denied",
    "error",
    "fail",
    "failed",
    "issue",
    "late",
    "negative",
    "problem",
    "reject",
    "rejected",
    "unhappy",
    "unresolved",
    "worse",
    "wrong",
    "no",
}
NEGATORS = {"no", "not", "never", "none", "neither", "nor", "without", "nothing"}


@lru_cache(maxsize=1)
def lemma():
    try:
        from nltk.stem import WordNetLemmatizer

        w = WordNetLemmatizer()
        w.lemmatize("words")
        return w.lemmatize
    except (ImportError, LookupError):
        return None


def normalize(s):
    s = re.sub("n['’]t\\b", " not", str(s).lower())
    words = re.findall(r"[^\W\d_]+", s)
    fn = lemma()
    return " ".join(fn(w) if fn else w for w in words if w not in STOP)


def vector():
    return TfidfVectorizer(
        preprocessor=normalize, ngram_range=(1, 3), max_features=3000, sublinear_tf=True
    )


def keywords(s):
    s = s.astype("string").fillna("").astype(str)
    v = vector()
    try:
        x = v.fit_transform(s)
    except ValueError as e:
        if "empty vocabulary" in str(e):
            return pd.DataFrame(
                columns=["phrase", "count", "documents", "weight", "example"]
            )
        raise
    counts = CountVectorizer(
        preprocessor=normalize, ngram_range=(1, 3), vocabulary=v.vocabulary_
    ).transform(s)
    a = pd.DataFrame(
        dict(
            phrase=v.get_feature_names_out(),
            count=np.asarray(counts.sum(0)).ravel(),
            documents=x.getnnz(axis=0),
            weight=np.asarray(x.mean(0)).ravel(),
        )
    ).nlargest(150, "weight")
    xc = x.tocsc()
    a["example"] = [s.iloc[xc.indices[xc.indptr[i]]][:300] for i in a.index]
    return a


def sentiment(text):
    """Return an explainable local sentiment signal with bounded negation scope."""
    raw = str(text or "")
    tokens = re.findall(r"[^\W\d_]+", raw.lower())
    score = 0
    positive_hits = 0
    negative_hits = 0
    negations = 0
    scope = 0
    for token in tokens:
        if token in NEGATORS:
            negations += 1
            scope = 3
            continue
        value = 1 if token in POSITIVE else -1 if token in NEGATIVE else 0
        if value:
            if value > 0:
                positive_hits += 1
            else:
                negative_hits += 1
            if scope:
                value *= -1
        score += value
        if scope:
            scope -= 1
    label = "positive" if score > 0 else "negative" if score < 0 else "neutral"
    return {
        "label": label,
        "score": int(score),
        "positive_hits": int(positive_hits),
        "negative_hits": int(negative_hits),
        "negations": int(negations),
        "words": int(len(tokens)),
        "characters": int(len(raw)),
    }


def text_insights(s):
    """Summarize one text column using terms, sentiment and volume statistics."""
    values = s.astype("string").fillna("").astype(str)
    rows = [sentiment(value) for value in values]
    labels = pd.Series([row["label"] for row in rows], dtype="string")
    return {
        "terms": keywords(values).head(60).to_dict("records"),
        "sentiment": {
            "rows": int(len(values)),
            "non_empty": int((values.str.strip() != "").sum()),
            "positive": int((labels == "positive").sum()),
            "negative": int((labels == "negative").sum()),
            "neutral": int((labels == "neutral").sum()),
            "average_score": float(np.mean([row["score"] for row in rows])) if rows else 0.0,
            "average_words": float(np.mean([row["words"] for row in rows])) if rows else 0.0,
            "average_characters": float(np.mean([row["characters"] for row in rows])) if rows else 0.0,
        },
        "samples": [dict(index=int(i) if isinstance(i, (int, np.integer)) else str(i), **row)
                    for i, row in zip(values.head(20).index, rows[:20])],
    }
