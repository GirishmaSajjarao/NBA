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
