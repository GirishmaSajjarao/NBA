def profile(d):
    m = int(d.isna().sum().sum())
    dup = int(d.duplicated().sum())
    return dict(
        rows=len(d),
        columns=len(d.columns),
        missing=m,
        duplicates=dup,
        quality=round(100 * (1 - m / d.size) * (1 - dup / len(d)), 1),
    )
