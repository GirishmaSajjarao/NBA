from .discovery import discover
from .target_detection import candidates
from .task_discovery import discover_tasks
from .utils import now
from uuid import uuid4

DEPENDENTS = [
    "cfg",
    "model",
    "rules",
    "records",
    "reviews",
    "inputs",
    "original",
    "explanations",
]


def commit(s, key, value):
    if key in ("cfg","model"):
        s.pop("policy_config",None)
        s.pop("policies",None)
    if key == "cfg":
        s.pop("candidate", None)
    for k in DEPENDENTS[DEPENDENTS.index(key) + 1 :]:
        s.pop(k, None)
    s.pop("selected_record", None)
    s[key] = value
    s.setdefault("log", []).append(dict(at=now(), stage=key, status="complete"))


def ingest(s, name, d, overrides=None):
    p = discover(d, overrides)
    targets = candidates(d, p)
    tasks = discover_tasks(d, p, targets)
    state = {k: s[k] for k in ("threshold", "sample") if k in s}
    state.update(
        dataset_id=uuid4().hex[:12],
        raw=d,
        data=d,
        name=name,
        profile=p,
        targets=targets,
        tasks=tasks,
        log=[dict(at=now(), stage="Discovery", status="complete")],
    )
    state["artifacts"] = {
        "understanding": dict(
            at=now(),
            status="complete",
            output=dict(
                dataset=name,
                rows=int(len(d)),
                columns=int(len(d.columns)),
                fields=[str(c) for c in d.columns],
                roles={str(k): str(v) for k, v in p.role.to_dict().items()},
                missing_cells=int(d.isna().sum().sum()),
                duplicate_rows=int(d.duplicated().sum()),
                target_candidates=[str(x) for x in targets.field.tolist()] if not targets.empty else [],
                recommended_tasks=[str(x.get("task_id")) for x in tasks],
            ),
        )
    }
    s.clear()
    s.update(state)


def save_records(s, x, rows, original):
    from .policy import apply
    apply(s,x,rows)
    workflow = uuid4().hex
    for r in rows:
        r.update(workflow_id=workflow, model_version=s.get("model",{}).get("version"),
                 predicted_outcome=r["ml_predicted_action"])
    commit(s, "records", rows)
    s.update(inputs=x, original=original, reviews=[], explanations={})
