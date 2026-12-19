import numpy as np, pandas as pd
from sklearn import metrics as m


def evaluate(pipe, x, y, reg):
    p = pipe.predict(x)
    if reg:
        a = dict(
            MAE=m.mean_absolute_error(y, p),
            MSE=m.mean_squared_error(y, p),
            RMSE=np.sqrt(m.mean_squared_error(y, p)),
            R2=m.r2_score(y, p),
        )
        if np.all(np.abs(y) > 1e-8):
            a["MAPE_fraction"] = m.mean_absolute_percentage_error(y, p)
        return a
    labels = sorted(set(y) | set(p))
    a = dict(
        accuracy=m.accuracy_score(y, p),
        balanced=m.balanced_accuracy_score(y, p),
        precision=m.precision_score(y, p, average="macro", zero_division=0),
        recall=m.recall_score(y, p, average="macro", zero_division=0),
        macro_F1=m.f1_score(y, p, average="macro"),
        weighted_F1=m.f1_score(y, p, average="weighted"),
        classes=m.classification_report(y, p, output_dict=True, zero_division=0),
        labels=labels,
        confusion=m.confusion_matrix(y, p, labels=labels).tolist(),
    )
    if len(pipe.classes_) == 2 and set(y) == set(pipe.classes_):
        z = (
            pipe.predict_proba(x)[:, 1]
            if hasattr(pipe, "predict_proba")
            else pipe.decision_function(x)
        )
        t = y == pipe.classes_[1]
        a.update(
            ROC_AUC=m.roc_auc_score(t, z),
            PR_AUC=m.auc(*m.precision_recall_curve(t, z)[1::-1]),
            positive=str(pipe.classes_[1]),
        )
    return a


def importance(pipe):
    m = pipe[-1]
    if hasattr(m, "feature_importances_"):
        v = m.feature_importances_
    elif hasattr(m, "coef_"):
        v = np.abs(np.atleast_2d(m.coef_)).mean(0)
    else:
        return {}
    names = pipe[0][-1].get_feature_names_out()
    return pd.Series(v, index=names).nlargest(30).to_dict()
