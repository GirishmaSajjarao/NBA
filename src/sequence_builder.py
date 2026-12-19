import pandas as pd
from .discovery import dates


def sequence(d, entity, time, event):
    if len({entity, time, event}) != 3:
        raise ValueError("Use three distinct fields")
    a = pd.DataFrame(
        dict(entity=d[entity], time=dates(d[time]), event=d[event]), index=d.index
    )
    if a.isna().any().any() or a.duplicated(["entity", "time"]).any():
        raise ValueError(
            "Resolve missing values, invalid times or tied times per entity"
        )
    a = a.sort_values(["entity", "time"])
    g = a.groupby("entity", sort=False)
    f = pd.DataFrame(index=a.index)
    f["current"] = a.event.astype(str)
    f["previous"] = g.event.shift()
    f["history"] = g.cumcount() + 1
    f["frequency"] = a.groupby(["entity", "event"]).cumcount() + 1
    f["gap_seconds"] = g.time.diff().dt.total_seconds()
    f["mean_gap_3"] = f.groupby(a.entity).gap_seconds.transform(
        lambda x: x.rolling(3, min_periods=1).mean()
    )
    f["as_of"] = a.time
    future = g.event.shift(-1)
    ends = g.time.shift(-1)
    return f, future, ends


SEQ = {
    "current": "category",
    "previous": "category",
    "history": "numeric",
    "frequency": "numeric",
    "gap_seconds": "numeric",
    "mean_gap_3": "numeric",
    "as_of": "datetime",
}
