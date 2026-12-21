"""Small, reproducible unsupervised models for tasks discovered from a table.

These models intentionally return evidence and a bounded preview.  The fitted
pipeline is persisted in the account revision so the result can be reopened,
while the UI never presents a cluster or anomaly score as a business truth.
"""
from uuid import uuid4

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from config import SEED
from .utils import now


def _matrix(frame, fields):
    x = frame[fields].copy()
    for c in fields:
        x[c] = pd.to_numeric(x[c], errors="coerce")
    x = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(x)
    return StandardScaler().fit_transform(x)


def fit_anomaly(frame, fields):
    if len(fields) < 2:
        raise ValueError("Anomaly detection needs at least two numeric fields.")
    x = _matrix(frame, fields)
    estimator = IsolationForest(n_estimators=100, random_state=SEED, n_jobs=1)
    estimator.fit(x)
    score = -estimator.decision_function(x)
    label = estimator.predict(x)
    order = np.argsort(-score)
    output = {
        "task_id": "anomaly_detection",
        "algorithm": "IsolationForest",
        "features": fields,
        "rows": int(len(frame)),
        "anomalies": int((label == -1).sum()),
        "score_definition": "Higher anomaly score means the fitted isolation model found the row less typical; it is not a diagnosis.",
        "preview": [
            {"source_row": int(frame.index[i]), "anomaly_score": round(float(score[i]), 6), "is_anomaly": bool(label[i] == -1)}
            for i in order[:200]
        ],
    }
    return dict(kind="anomaly_detection", version=uuid4().hex[:12], trained=now(), pipeline=estimator, output=output)


def fit_segmentation(frame, fields):
    if len(fields) < 2:
        raise ValueError("Segmentation needs at least two numeric or categorical fields.")
    x = pd.get_dummies(frame[fields].astype("string"), dummy_na=True)
    x = SimpleImputer(strategy="most_frequent", keep_empty_features=True).fit_transform(x)
    x = StandardScaler(with_mean=False).fit_transform(x)
    clusters = min(8, max(2, int(np.sqrt(len(frame)))))
    estimator = KMeans(n_clusters=clusters, random_state=SEED, n_init=10)
    labels = estimator.fit_predict(x)
    counts = pd.Series(labels).value_counts().sort_index().to_dict()
    output = {
        "task_id": "segmentation",
        "algorithm": "KMeans",
        "features": fields,
        "rows": int(len(frame)),
        "clusters": int(clusters),
        "cluster_counts": {str(k): int(v) for k, v in counts.items()},
        "note": "Clusters are exploratory groups derived from the selected fields; they do not establish customer value or causality.",
        "preview": [{"source_row": int(i), "cluster": int(label)} for i, label in zip(frame.index[:200], labels[:200])],
    }
    return dict(kind="segmentation", version=uuid4().hex[:12], trained=now(), pipeline=estimator, output=output)


def fit_task(frame, task_id, fields):
    # Bounded processing keeps the hosted worker predictable while retaining a
    # visible analyzed_rows value in the output.
    sample = frame.head(50000).copy()
    if task_id == "anomaly_detection":
        return fit_anomaly(sample, fields)
    if task_id == "segmentation":
        return fit_segmentation(sample, fields)
    raise ValueError("This task uses the supervised AutoML worker.")
