from src.sequence_builder import sequence
from src.automl import train
import pandas as pd, pytest


def test_causal(data):
    d = data["D"]
    args = ("entity_id", "observed", "event")
    x, y, end = sequence(d, *args)
    assert y.isna().sum() == 6
    z = d.copy()
    z.loc[6, "event"] = "changed"
    a, b, _ = sequence(z, *args)
    pd.testing.assert_series_equal(x.loc[0], a.loc[0])
    assert b.loc[0] == "changed"
    with pytest.raises(ValueError):
        sequence(pd.concat([d, d.head(1)], ignore_index=True), *args)
    m = train(
        d,
        dict(
            entity=args[0],
            time=args[1],
            target=args[2],
            roles={},
            objective="Next event",
        ),
    )
    assert (
        m["split"]["purged"] == 6
        and m["split"]["last_train_label"] < m["split"]["first_test"]
    )
