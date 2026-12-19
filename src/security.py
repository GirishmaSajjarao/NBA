from zipfile import ZipFile
from io import BytesIO
import re
from config import MAX_MB


def validate(name, data):
    ext = name.lower().split(".")[-1]
    if ext not in ["csv", "xlsx", "xls", "json", "parquet"] or not 0 < len(data) <= MAX_MB * 1048576:
        raise ValueError(f"Use a nonempty CSV, Excel, JSON or Parquet up to {MAX_MB} MB.")
    if ext == "xlsx":
        with ZipFile(BytesIO(data)) as z:
            if sum(x.file_size for x in z.infolist()) > 160 * 1048576 or any(
                "vbaproject" in n.lower() for n in z.namelist()
            ):
                raise ValueError("Oversized or macro-enabled workbook.")
    if ext == "xls" and not data.startswith(bytes.fromhex("d0cf11e0")):
        raise ValueError("Invalid XLS signature")
    return ext


def safe(v):
    if isinstance(v, str):
        v = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", v)
        if v.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
            return "'" + v
    return v
