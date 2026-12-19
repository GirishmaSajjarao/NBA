# Scale measurements
Windows CPU runs used a fresh Python process per size. Run python scale31.py from the project root to reproduce. The raw measurements are in evidence/performance.csv. Times are single runs, not capacity guarantees. Other work, including a Docker build, ran on this machine during measurement.

## Workload
A fixed seed creates tabular cases with a categorical channel, elapsed hours, a noisy risk score with missing values, remarks and a delayed or timely label. Ten percent are unlabeled. CSV loading, discovery, target hints and median cleaning form the processing interval. Training uses the two numeric fields plus channel, fold-specific transformations, three inner folds and a separate holdout. The 120-second search deadline is cooperative. Embeddings, LLM requests, per-row SHAP, persistence and the UI are outside this benchmark.

## Observations
1,000 records. Processing 0.149 s. Training 4.567 s. Median prediction batch of 100 took 12.638 ms. Decisions and nearest cases took 0.140 s. Sampled peak 163.71 MiB. Total 4.922 s.
10,000 records. Processing 0.477 s. Training 18.293 s. Median prediction batch of 1,000 took 14.213 ms. Decisions and nearest cases took 0.843 s. Sampled peak 174.51 MiB. Total 19.683 s.
50,000 records. Processing 1.506 s. Training 128.056 s. Median prediction batch of 5,000 took 32.207 ms. Decisions and nearest cases took 4.633 s. Sampled peak 230.96 MiB. Total 134.350 s.

## Interpretation
The median uses five prediction batches. Total time includes all five. Peak is process working set sampled approximately every 30 ms. It excludes other applications and may miss brief peaks. Five candidates completed at 50,000 rows compared with ten at the smaller sizes. Search checks between fits cannot interrupt a running estimator.

The previous evidence lookup sorted every reference score to retrieve three. Partial selection plus sorting three scores took 7.807 ms versus 19.990 ms for full sorting on 100 queries against 5,000 references in the largest run. The harness verifies score equivalence. Ties can return different record IDs. This is an isolated operation comparison. Training remains the dominant cost.
