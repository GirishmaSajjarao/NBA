# Data pipeline
Upload Dataset and Batch Prediction share src/loader.py. CSV detection handles UTF BOMs, UTF-8 and Latin-1 fallback. Review the delimiter, header and encoding. Workbook selection reads worksheet dimensions and suggests a header from populated rows. JSON accepts a flat array of objects. Parquet uses PyArrow metadata checks. Default maximums are 25 MiB, 100,000 rows, 500 fields and four million cells. Use simple unique field names.

## Profiling
Role inference considers dtype, name, uniqueness, parseability and phrase length. Heuristic confidence does not measure statistical certainty. Sensitive-name and sampled pattern checks are incomplete. Confirm roles before exploring. Changing roles ingests a fresh revision. Target hints never establish prediction timing.

## Quality
Quality = 100 × (1 - missing cells / all cells) × (1 - duplicate rows / all rows). Exact duplicates count after the first occurrence. A perfectly populated dataset can still be invalid. Review ranges and semantic consistency independently.
Preview cleaning before applying. Re-run preview after changing controls. Clipping supports IQR fences, standard deviation and scaled median absolute deviation. KNN is limited to 5,000 rows. Isolation Forest highlights unusual numeric rows for inspection. Undo restores the original. Cleaning affects exploration only.

## Analysis
Explore numeric relationships, categorical frequencies with Wilson intervals, time gaps and text lengths. The selected sample limits chart and summary calculations. Pearson measures linear association. Welch compares two independent means. ANOVA compares group means under variance assumptions. Check chi-square expected counts and control for repeated tests before drawing conclusions.
