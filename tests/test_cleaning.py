import pytest, pandas as pd
from src.discovery import discover
from src.cleaning import clean


@pytest.mark.parametrize(
    "method", ["KNN", "Mean", "Median", "Mode", "Constant", "ffill", "bfill"]
)
def test_clean(data, method):
    d = data["E"]
    old = d.copy()
    a, r = clean(d, discover(d).role, method, duplicates=True, case=True)
    assert r["removed_duplicates"] == 4 and not a.signal.isna().any()
    pd.testing.assert_frame_equal(d, old)
