# Final verification for v3.2.0

On 19 December 2026 the full Windows suite passed 79 tests with zero failures and three SHAP deprecation warnings. The 3.2 ingestion suite adds nine focused cases for CSV, XLS, XLSX, JSON, Parquet, checksum rejection, interrupted uploads, cancellation, account isolation and incremental local learning. The React production build completed successfully.

The live Render test accepted synthetic 170,189-row and 250,000-row files through the chunked stored-table endpoint. It verified source SHA-256, row counts, bounded previews, downstream analysis, batch scoring, human review and NDJSON-compatible result access. See `PERFORMANCE_32.md` and `INGESTION.md` for measured limits and hosting constraints.

## Previous 3.1.0 verification
On 19 December 2026 the full Windows suite passed 57 of 57 tests in 128.248 seconds, with no skips. TEST_CASES_31.csv contains the measured test durations. GitHub Actions also passed on the initial application commit. The production React build completed with two library directive warnings.

Both public Edge journeys and the synthetic API test passed on Render. See DEPLOYMENT_STATUS.md for the complete scope and local Docker dependency limitation. The earlier Edge timeout under resource pressure did not recur. The guided QA relevance checks are separate from the automated test suite.

## Earlier local release

Windows, 19 December 2026. The full suite completed with 55 passed, zero failed, zero skipped in 154.84 seconds. Three pending deprecation warnings came from SHAP plotting. TEST_CASES_31.csv was extracted from JUnit XML. The API tests include sign-in, isolation, approval gates, restart persistence, simulated provider responses, timeout recovery and a synthetic decision dossier.

The separate interview_test.py Edge journey completed all eleven stages including Optuna, SHAP, operator review, evidence and QA PDF download. The mobile view was checked at 390 by 844. Browser captures are included in the handbook. Two independent legacy lexical relevance checks still missed in the in-app demonstration. They are reported separately from pytest. EVALUATION.md describes the 108-query benchmark and local tool probes. PERFORMANCE.md covers measured scale.

XGBoost, CatBoost, LightGBM and spaCy passed the optional smoke tests. No hosted Gemini credentials were configured. Docker Desktop started for the Compose attempt. During image extraction Docker reported incomplete deflate data and its engine became unavailable. Compose syntax validation succeeded. Container startup and a live Gemini response remain unverified. Use the native deployment.

## Historical 3.0 verification record
Final Windows run on 19 December 2026: 50 passed, zero skipped and zero failures in 118.28 seconds. Three warnings came from deprecated plotting calls in SHAP. The new restart test verifies the session, dataset and Copilot history survive API process replacement. See TEST_CASES.csv for the JUnit case names and timings. The original API test was adapted to authenticate and use an owned vault. The browser journey used Edge at 1460 by 1020 and 390 by 844. It exercised account creation, grouped training, activation, policy drafts, generation, review, investigation, evidence search, refresh, mobile navigation, Copilot and sign-out.

## ML and explanations
Three Optuna trials completed in the A_classification smoke run. The resulting winning pipeline was logistic regression. Its sampled SHAP baseline of 0.473035 plus 0.564150 and -0.039161 reproduces a predicted probability of approximately 0.998024. The additivity test has absolute tolerance 0.00001. This single example does not establish accuracy or calibration.

## Retrieval at two
The five-query synthetic benchmark used six passages. TF-IDF and BM25 each achieved precision 0.30, recall 0.50, MRR 0.60, hit rate 0.60 and NDCG 0.523. Hybrid with MiniLM achieved 0.60, 1.00, 0.90, 1.00 and 0.926. MiniLM achieved 0.60, 1.00, 1.00, 1.00 and 1.00. These are measurements of this small labeled example only.

## Demonstrations
All six verify_demo.py workflows generated 30 synthetic decisions each with case and keyword evidence, human-review examples, restored snapshots and report checks. Grouped holdout macro F1 was 0.9255 for banking, 0.7957 for commerce, 0.6762 for healthcare, 0.7962 for IT service, 0.7945 for maintenance and 0.7875 for sales.

## Boundaries
Windows setup imports and the production Vite build succeeded. Lucide issued client directive warnings. Live external LLMs were not contacted. Docker had no running engine. Optional third-party boosters and spaCy entities were not validated. No independent penetration test, accessibility certification or operational effect study was performed.
