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
    target_rows = targets.to_dict("records") if not targets.empty else []
    target_fields = [row.get("field") for row in target_rows]
    rows_out = []

    for target in target_rows:
        objective = target.get("objective")
        field = target.get("field")
        reason = target.get("reason", "The field is a candidate outcome.")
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
    else:
        rows_out.append(_row(
            "forecasting", "Time-series forecasting", "Forecasting", False, 0,
            "A forecast requires both a time field and a numeric measure.",
            [f"date_fields={len(dates)}", f"numeric_fields={len(numeric)}"],
            ["Add a parseable date or datetime column and a numeric measure."],
        ))

    if len(numeric) >= 2 and rows >= 30:
        rows_out.append(_row(
            "anomaly_detection", "Anomaly detection", "Anomaly detection", True, 0.68,
            "The dataset has multiple numeric signals and enough rows for an unsupervised baseline.",
            [f"numeric_fields={len(numeric)}", f"rows={rows}", "no fabricated labels required"],
            ["Review flagged observations because anomaly scores are not diagnoses."],
        ))
    else:
        rows_out.append(_row(
            "anomaly_detection", "Anomaly detection", "Anomaly detection", False, 0.25,
            "An unsupervised numeric baseline needs at least two numeric fields and 30 rows.",
            [f"numeric_fields={len(numeric)}", f"rows={rows}"],
            ["Provide at least two numeric fields and 30 rows."],
        ))

    if len(numeric) + len(categories) >= 2 and rows >= 30:
        rows_out.append(_row(
            "segmentation", "Customer or record segmentation", "Clustering", True, 0.62,
            "The dataset has multiple usable numeric or categorical fields for an exploratory segmentation.",
            [f"numeric_fields={len(numeric)}", f"category_fields={len(categories)}", f"rows={rows}"],
            ["Clusters are exploratory groups and do not establish business meaning automatically."],
        ))
    else:
        rows_out.append(_row(
            "segmentation", "Customer or record segmentation", "Clustering", False, 0.2,
            "Segmentation requires at least two usable numeric or categorical fields and 30 rows.",
            [f"usable_fields={len(numeric) + len(categories)}", f"rows={rows}"],
            ["Provide at least two usable fields and 30 rows."],
        ))

    if text:
        rows_out.append(_row(
            "text_intelligence", "Text intelligence", "NLP", True, 0.72,
            "Text fields are available for terms, sentiment and optional named-entity analysis.",
            [f"text_fields={','.join(text[:5])}"],
            ["A labeled NLP target is still required for supervised text classification."],
        ))

    repeated_entity = next((c for c in identifiers if df[c].nunique(dropna=True) < rows), None)
    action = next((c for c in categories if re.search("action|stage|step|status|event", c, re.I)), None)
    if repeated_entity and dates and action:
        rows_out.append(_row(
            "next_step", "Next-step prediction", "Next event", True, 0.76,
            "Repeated entities, an observation time and an action-like category support ordered sequences.",
            [f"entity={repeated_entity}", f"time={dates[0]}", f"event={action}"],
            ["Confirm that the next event label is available before model training."],
        ))
    else:
        rows_out.append(_row(
            "next_step", "Next-step prediction", "Next event", False, 0.18,
            "Next-step prediction needs repeated entities, time ordering and an action-like event field.",
            [f"repeated_entity={repeated_entity or 'none'}", f"date_fields={len(dates)}", f"event_field={action or 'none'}"],
            ["Provide repeated entity IDs, a parseable time field and an action, stage or event column."],
        ))

    return sorted(rows_out, key=lambda item: (not item["eligible"], -item["suitability"], item["name"]))
