import pandas as pd, csv
from io import BytesIO, StringIO
from .security import validate
from config import MAX_ROWS, MAX_COLUMNS, MAX_CELLS


def detect(b):
    enc = "utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        s = b.decode(enc)
    except UnicodeError:
        enc = "latin1"
        s = b.decode(enc)
    if "\x00" in s:
        raise ValueError("Binary file or incorrect encoding")
    try:
        sep = csv.Sniffer().sniff(s[:8192], delimiters=",;|\t").delimiter
    except csv.Error:
        sep = max(",;|\t", key=s.partition("\n")[0].count)
    return enc, sep


def sheets(b):
    with pd.ExcelFile(BytesIO(b)) as f:
        return {
            n: (
                (s.max_row, s.max_column)
                if hasattr(s, "max_row")
                else (s.nrows, s.ncols)
            )
            for n in f.sheet_names
            for s in [f.book[n] if f.engine == "openpyxl" else f.book.sheet_by_name(n)]
        }


def load(name, b, sheet=0, header=0, encoding=None, sep=None, limit=MAX_ROWS):
    ext = validate(name, b)
    if ext == "json":
        import json
        rows = json.loads(b)
        if not isinstance(rows,list) or not rows or len(rows)>limit or any(
            not isinstance(row,dict) or any(isinstance(v,(dict,list)) for v in row.values()) for row in rows
        ):
            raise ValueError("Use a JSON array of flat records")
        fields = set().union(*(r.keys() for r in rows))
        if len(fields)>MAX_COLUMNS or len(fields)*len(rows)>MAX_CELLS:
            raise ValueError("JSON dimensions exceed limits")
        df = pd.DataFrame(rows)
    elif ext == "parquet":
        import pyarrow.parquet as pq
        f = pq.ParquetFile(BytesIO(b))
        meta = f.metadata
        if meta.num_rows>limit or meta.num_columns>MAX_COLUMNS or meta.num_rows*meta.num_columns>MAX_CELLS or sum(meta.row_group(i).total_byte_size for i in range(meta.num_row_groups))>160*1048576 or any(field.type.num_fields for field in f.schema_arrow):
            raise ValueError("Use a flat Parquet table within limits")
        df = f.read().to_pandas(ignore_metadata=True)
    elif ext == "csv":
        if not encoding or not sep:
            e, d = detect(b)
            encoding = encoding or e
            sep = sep or d
        s = b.decode(encoding)
        if "\x00" in s:
            raise ValueError("Check encoding")
        reader = csv.reader(StringIO(s), delimiter=sep, strict=True)
        widths = []
        for row in reader:
            if row:
                widths.append(len(row))
            if len(row) > MAX_COLUMNS or len(widths) > limit + (header or 0) + 1:
                raise ValueError("File exceeds the configured row or column limit")
        if (
            header != None
            and len(widths) > header
            and any(w != widths[header] for w in widths[header + 1 :])
        ):
            raise ValueError(
                "Inconsistent field counts. Check delimiter, header or repair malformed rows."
            )
        df = pd.read_csv(StringIO(s), sep=sep, header=header, nrows=limit + 1)
    else:
        dims = sheets(b)
        key = list(dims)[sheet] if isinstance(sheet, int) else sheet
        nr, nc = dims[key]
        if (nc or 0) > MAX_COLUMNS or (nr or 0) * (nc or 0) > MAX_CELLS:
            raise ValueError("Worksheet dimensions exceed the safe processing limit")
        df = pd.read_excel(BytesIO(b), sheet_name=sheet, header=header, nrows=limit + 1)
    if df.empty or len(df) > limit or df.shape[1] > MAX_COLUMNS or df.size > MAX_CELLS:
        raise ValueError(f"Use 1–{limit} rows, ≤{MAX_COLUMNS} columns and ≤{MAX_CELLS:,} cells.")
    df.columns = df.columns.astype(str).str.strip()
    if not df.columns.is_unique:
        raise ValueError("Provide unique headers")
    return df
