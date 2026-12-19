import pandas as pd, numpy as np
from .nlp_keywords import keywords


def recommend(
    x, model=None, rules=None, threshold=0.7, force=False, texts=(), prefix="R"
):
    if x.empty:
        return []
    rules = rules or {}
    pred = prob = None
    if model:
        pipe = model["pipe"]
        pred = pipe.predict(x)
        if hasattr(pipe, "predict_proba"):
            prob = pipe.predict_proba(x)
    terms = [[] for _ in range(len(x))]
    for c in texts:
        if c not in x:
            continue
        if model and model["roles"].get(c) == "text":
            v = pipe[0][-1].named_transformers_[
                "f" + str(list(model["roles"]).index(c))
            ]
            mat = v.transform(x[c].astype("string").fillna("").astype(str))
            names = v.get_feature_names_out()
            for j, row in enumerate(mat):
                terms[j] += names[row.indices[row.data.argsort()[::-1][:4]]].tolist()
        else:
            from .nlp_keywords import normalize

            top = keywords(x[c]).phrase.head(80)
            for j, v in enumerate(x[c]):
                s = " " + normalize(v) + " "
                terms[j] += [k for k in top if " " + k + " " in s][:4]
    out = []
    for j, (idx, row) in enumerate(x.iterrows()):
        p = str(pred[j]) if pred is not None else None
        probs = (
            dict(zip(map(str, pipe.classes_), map(float, prob[j])))
            if prob is not None
            else {}
        )
        conf = probs.get(p)
        missing = row.index[row.isna()].tolist()
        ev = [f"{len(missing)} missing fields"]
        limits = []
        rule = rules.get(p)
        if model:
            if p in model["history"]:
                ev.append(f"{model['history'][p]} training examples of predicted class")
            else:
                ev.append(
                    "Training median "
                    + str(model["history"].get("median", "unseen class"))
                )
            if model["config"]["objective"] == "Next event":
                ev.append(
                    f"{row['history']} events through {row['as_of']}, current event {row['current']}"
                )
            limits.append(
                "Historical predictions do not establish the optimal intervention."
            )
            if conf is not None:
                limits.append("Model probabilities are not independently calibrated.")
            else:
                limits.append("No class probability available.")
            if model["weak"]:
                limits.append("Weak evaluation result.")
        else:
            limits.append("Rule-based only. No confirmed supervised model.")
        if not rule and model:
            limits.append(
                "A predicted label alone is insufficient to select an intervention."
            )
        if missing:
            limits.append("Missing inputs include " + ", ".join(missing[:6]))
        review = bool(
            force
            or not rule
            or missing
            or conf is None
            or conf < threshold
            or (model and model["weak"])
        )
        if rule:
            action, step = rule
            why = f"Approved mapping for predicted class {p}."
        elif missing:
            action = "Verify missing inputs"
            step = "Check the source for " + ", ".join(missing[:4])
            why = "Required context may be incomplete."
        elif model:
            action = "Review forecast"
            step = f"Check prediction {p} against the original record and define an approved response."
            why = "No approved intervention mapping for this forecast."
        else:
            action = "Collect outcome"
            step = "Record the observed outcome and when it became known."
            why = "No supervised outcome has been confirmed."
        out.append(
            dict(
                record_id=f"{prefix}-{idx}",
                recommended_action=action,
                next_step=step,
                rationale=why + " " + " · ".join(ev),
                supporting_keywords=terms[j],
                ml_predicted_action=p,
                ml_confidence=conf,
                predicted_probabilities=probs,
                priority=(
                    "High"
                    if missing or (conf is not None and conf < threshold)
                    else "Normal" if review else "Low"
                ),
                suggested_timeframe=None,
                evidence=ev,
                requires_human_review=review,
                limitations=limits,
            )
        )
    return out
