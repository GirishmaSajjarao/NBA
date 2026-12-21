"""Evidence-based task suitability discovery for arbitrary tabular datasets."""
import re

import pandas as pd


def _row(task_id, name, objective, eligible, score, reason, evidence, blockers=None):
    return {
        "task_id": task_id,
        "name": name,
        "objective": objective,
        "status": "recommended" if eligible else "not_suitable",
        "eligible": bool(eligible),
        "suitability": round(float(max(0, min(1, score))), 2),
        "reason": reason,
        "evidence": evidence,
        "blockers": blockers or [],
    }


def _feature_config(fields, target=None, entity=None, time=None, objective="Classification"):
    """Build a conservative, leakage-aware training proposal from discovered roles."""
    usable = fields.loc[
        fields.role.isin(["numeric", "category", "boolean", "date", "datetime", "text"])
        & ~fields.sensitive
    ]
    features = [c for c in usable.field.tolist() if c not in {target, entity, time}][:40]
    if objective == "Next event":
        features = []
    return {
        "objective": objective,
        "target": target,
        "features": features,
        "entity": entity,
        "time": time,
        "trials": 3,
        "trees": 100,
    }


def discover_tasks(df, profile, targets=None):
    """Return explainable task recommendations without fabricating labels or outputs."""
    targets = targets if targets is not None else pd.DataFrame()
    rows = len(df)
    fields = profile.reset_index()
    numeric = fields.loc[fields.role == "numeric", "field"].tolist()
    dates = fields.loc[fields.role.isin(["date", "datetime"]), "field"].tolist()
    text = fields.loc[fields.role == "text", "field"].tolist()
    categories = fields.loc[fields.role.isin(["category", "boolean"]), "field"].tolist()
    identifiers = fields.loc[fields.role == "identifier", "field"].tolist()
    repeated_entity = next((c for c in identifiers if df[c].nunique(dropna=True) < rows), None)
    time_field = dates[0] if dates else None
    target_rows = targets.to_dict("records") if not targets.empty else []
    target_fields = [row.get("field") for row in target_rows]
    rows_out = []

    for target in target_rows:
        objective = target.get("objective")
        field = target.get("field")
        reason = target.get("reason", "The field is a candidate outcome.")
        semantic = str(field).lower()
        task_family = "classification" if objective == "Classification" else "regression"
        if re.search(r"denial|denied|approve|approval|claim", semantic):
            task_family = "claim_denial_prediction"
        elif re.search(r"churn|cancel|retention|renew", semantic):
            task_family = "churn_prediction"
        elif re.search(r"collection|payment|revenue|amount|balance|outstanding", semantic):
            task_family = "collection_forecasting" if objective == "Regression" and time_field else "regression"
        suggested = _feature_config(
            fields,
            target=field,
            entity=repeated_entity,
            time=time_field,
            objective=objective,
        )
        rows_out.append(_row(
            f"{objective.lower()}:{field}",
            f"{objective} prediction",
            objective,
            True,
            0.9 if "Outcome-like" in reason else 0.7,
            f"Column `{field}` is a supported {objective.lower()} target candidate.",
            [f"target={field}", reason],
            ["Confirm that the target is known at prediction time before training."],
        ))
        rows_out[-1].update(task_family=task_family, trainable=bool(suggested["features"]), suggested_config=suggested)

    if dates and numeric:
        time_field = dates[0]
        value_field = next((c for c in numeric if c not in target_fields), numeric[0])
        valid_time = pd.to_datetime(df[time_field], errors="coerce", utc=True).notna().mean()
        rows_out.append(_row(
            "forecasting",
            "Time-series forecasting",
            "Forecasting",
            rows >= 20 and valid_time >= 0.8,
            0.82 if rows >= 20 and valid_time >= 0.8 else 0.35,
            "A time field and numeric measure are available for an ordered forecast.",
            [f"time={time_field}", f"measure={value_field}", f"valid_time={valid_time:.0%}", f"rows={rows}"],
            [] if rows >= 20 and valid_time >= 0.8 else ["Need at least 20 rows and 80% parseable timestamps."],
        ))
        rows_out[-1].update(
            task_family="collection_forecasting" if re.search(r"collection|payment|revenue|amount|balance", value_field, re.I) else "forecasting",
            trainable=rows >= 20 and valid_time >= 0.8,
            suggested_config=_feature_config(fields, target=value_field, entity=repeated_entity, time=time_field, objective="Regression"),
        )
    else:
        rows_out.append(_row(
            "forecasting", "Time-series forecasting", "Forecasting", False, 0,
            "A forecast requires both a time field and a numeric measure.",
            [f"date_fields={len(dates)}", f"numeric_fields={len(numeric)}"],
            ["Add a parseable date or datetime column and a numeric measure."],
        ))
        rows_out[-1].update(task_family="forecasting", trainable=False, suggested_config=None)

    if len(numeric) >= 2 and rows >= 30:
        rows_out.append(_row(
            "anomaly_detection", "Anomaly detection", "Anomaly detection", True, 0.68,
            "The dataset has multiple numeric signals and enough rows for an unsupervised baseline.",
            [f"numeric_fields={len(numeric)}", f"rows={rows}", "no fabricated labels required"],
            ["Review flagged observations because anomaly scores are not diagnoses."],
        ))
        rows_out[-1].update(task_family="anomaly_detection", trainable=True, suggested_config={"objective":"Anomaly detection","features":numeric[:40]})
    else:
        rows_out.append(_row(
            "anomaly_detection", "Anomaly detection", "Anomaly detection", False, 0.25,
            "An unsupervised numeric baseline needs at least two numeric fields and 30 rows.",
            [f"numeric_fields={len(numeric)}", f"rows={rows}"],
            ["Provide at least two numeric fields and 30 rows."],
        ))
        rows_out[-1].update(task_family="anomaly_detection", trainable=False, suggested_config=None)

    if len(numeric) + len(categories) >= 2 and rows >= 30:
        rows_out.append(_row(
            "segmentation", "Customer or record segmentation", "Clustering", True, 0.62,
            "The dataset has multiple usable numeric or categorical fields for an exploratory segmentation.",
            [f"numeric_fields={len(numeric)}", f"category_fields={len(categories)}", f"rows={rows}"],
            ["Clusters are exploratory groups and do not establish business meaning automatically."],
        ))
        rows_out[-1].update(task_family="segmentation", trainable=True, suggested_config={"objective":"Clustering","features":(numeric + categories)[:40]})
    else:
        rows_out.append(_row(
            "segmentation", "Customer or record segmentation", "Clustering", False, 0.2,
            "Segmentation requires at least two usable numeric or categorical fields and 30 rows.",
            [f"usable_fields={len(numeric) + len(categories)}", f"rows={rows}"],
            ["Provide at least two usable fields and 30 rows."],
        ))
        rows_out[-1].update(task_family="segmentation", trainable=False, suggested_config=None)

    if text:
        rows_out.append(_row(
            "text_intelligence", "Text intelligence", "NLP", True, 0.72,
            "Text fields are available for terms, sentiment and optional named-entity analysis.",
            [f"text_fields={','.join(text[:5])}"],
            ["A labeled NLP target is still required for supervised text classification."],
        ))
        rows_out[-1].update(task_family="text_intelligence", trainable=False, suggested_config=None)

    action = next((c for c in categories if re.search("action|stage|step|status|event", c, re.I)), None)
    if repeated_entity and dates and action:
        rows_out.append(_row(
            "next_step", "Next-step prediction", "Next event", True, 0.76,
            "Repeated entities, an observation time and an action-like category support ordered sequences.",
            [f"entity={repeated_entity}", f"time={dates[0]}", f"event={action}"],
            ["Confirm that the next event label is available before model training."],
        ))
        rows_out[-1].update(
            task_family="next_step_prediction",
            trainable=True,
            suggested_config=_feature_config(fields, target=action, entity=repeated_entity, time=dates[0], objective="Next event"),
        )
    else:
        rows_out.append(_row(
            "next_step", "Next-step prediction", "Next event", False, 0.18,
            "Next-step prediction needs repeated entities, time ordering and an action-like event field.",
            [f"repeated_entity={repeated_entity or 'none'}", f"date_fields={len(dates)}", f"event_field={action or 'none'}"],
            ["Provide repeated entity IDs, a parseable time field and an action, stage or event column."],
        ))
        rows_out[-1].update(task_family="next_step_prediction", trainable=False, suggested_config=None)

    return sorted(rows_out, key=lambda item: (not item["eligible"], -item["suitability"], item["name"]))
