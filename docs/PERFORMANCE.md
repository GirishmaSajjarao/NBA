# Performance and scale verification

Measurements use synthetic CSV data and fresh Python processes where noted. They are single observations, not capacity guarantees. The raw benchmark harness is `benchmark32.py`, and the large-table path uses SHA-256 manifests, 4 MiB chunks, a deterministic analysis sample and account-scoped stored tables.

## CPU model workflow baseline

The baseline generator contains a categorical channel, elapsed hours, a noisy risk score with missing values, remarks and a delayed or timely label. Processing includes CSV loading, discovery, target hints and median exploratory cleaning. Training uses two numeric fields plus channel, fold-specific transformations, three inner folds and a separate holdout. Embeddings, provider calls, per-row SHAP, persistence and UI rendering are outside this baseline.

| Records | Processing | Training | Median prediction batch | Decisions and neighbors | Peak RSS | Total |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.149 s | 4.567 s | 12.638 ms | 0.140 s | 163.71 MiB | 4.922 s |
| 10,000 | 0.477 s | 18.293 s | 14.213 ms | 0.843 s | 174.51 MiB | 19.683 s |
| 50,000 | 1.506 s | 128.056 s | 32.207 ms | 4.633 s | 230.96 MiB | 134.350 s |

The prediction median uses five batches. Peak working set was sampled approximately every 30 ms. Five candidates completed at 50,000 rows compared with ten at smaller sizes. Search checks between fits are cooperative and cannot interrupt an estimator already running. Partial selection of three evidence scores took 7.807 ms versus 19.990 ms for full sorting on 100 queries against 5,000 references, with equivalent scores.

## Ingestion and hosted scoring

| Records | File bytes | Local upload | Local scan | Local RSS | Local batch | Render upload | Render scan | Render RSS | Render batch | Predictions |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 165,369 | 1.234 s | 1.761 s | 271.9 MiB | 0.999 s | 1.234 s | 1.761 s | 271.9 MiB | 0.999 s | 100 |
| 5,000 | 833,866 | 2.063 s | 2.698 s | 272.4 MiB | 3.509 s | 2.063 s | 2.698 s | 272.4 MiB | 3.509 s | 500 |
| 10,000 | 1,673,173 | 5.203 s | 4.020 s | 272.4 MiB | 6.906 s | 5.203 s | 4.020 s | 272.4 MiB | 6.906 s | 1,000 |
| 50,000 | 8,437,870 | 15.078 s | 15.783 s | 272.6 MiB | 26.806 s | 15.078 s | 15.783 s | 272.6 MiB | 26.806 s | 5,000 |
| 100,000 | 16,931,177 | 27.938 s | 36.407 s | 272.9 MiB | 50.924 s | 27.938 s | 36.407 s | 272.9 MiB | 50.924 s | 10,000 |
| 170,189 | 28,924,054 | 1.406 s | 30.968 s | 41.5 MiB | 33.110 s | 50.000 s | 67.841 s | 254.9 MiB | 94.610 s | 17,019 |
| 250,000 | 110,061,085 | — | — | — | — | 183.828 s | 172.079 s | 273.8 MiB | 131.408 s | 25,000 |

The 170,189-row hosted file retained its SHA-256 and row count. Its downstream workflow completed cleaning, NLP, hybrid retrieval, agent execution, Optuna, SHAP, review, PDF export and batch scoring. The 250,000-row hosted file retained its row count and completed batch scoring.

## Incremental local worker

The native worker scanned the 170,189-row source without the hosted sample cap. It used 107,229 training rows, 30,481 validation rows and 15,460 test rows. Validation accuracy was 0.97828 and test accuracy was 0.97846. It produced 17,019 eligible predictions. The worker is limited to complete finite numeric predictors and keeps its data on the local machine.

## Limits and interpretation

The hosted stored-table path accepts files up to 110 MiB, 250,000 rows and 200 columns. It uses 4 MiB verified chunks and analyzes up to 5,000 rows on Render. The local path permits a 25,000-row sample by default. XLS is limited to 20 MiB and expanded XLSX input to 180 MiB. Direct legacy endpoints retain smaller request guards. The free Render service has one 512 MiB-class instance, no persistent disk and one worker. Observed RSS stayed below 300 MiB in these runs, but replacement, concurrent load and different schemas can change behavior.
