import pytest
from pathlib import Path
from src.loader import load, sheets


def test_csv():
    assert load("a.csv", "café;x\n3;4".encode("latin1")).shape == (1, 2)


@pytest.mark.parametrize(
    "filename,b",
    [
        ("bad.py", b"abc"),
        ("file.csv", b""),
        ("a.csv", b"a,b\n1,2,3\n4,5"),
        ("a.xls", b"fake"),
    ],
)
def test_bad(filename, b):
    with pytest.raises(ValueError):
        load(filename, b, sep=",", encoding="utf8")


def test_workbook():
    b = Path("sample_data/J_workbook.xlsx").read_bytes()
    assert len(sheets(b)) == 2 and load("a.xlsx", b, "History").shape == (144, 3)


def test_legacy():
    b = Path("sample_data/K_legacy.xls").read_bytes()
    assert sheets(b)["Legacy"] == (3, 2)
    assert load("sample.xls", b).measure.sum() == 6
