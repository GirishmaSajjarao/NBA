# NEXTGEN AI 3.2 completion matrix

| Scope | Verification | Evidence or limit |
|---|---|---|
| Gemini structured requests | Protocol tested, live unverified | src/planner.py, tests/test_31.py. No key was configured. |
| Bounded tool planning | Local paths verified | 18 local tasks and 12 simulated invalid-call probes in evidence/agents.json. Provider choice unverified live. |
| Decision dossier | Verified for guided claim | src/insights.py, web/Guide.tsx, interview_test.py. Unknown quantities remain unavailable. |
| Retrieval | 108 labeled synthetic queries | EVALUATION.md, evaluation/*.tsv and evidence/retrieval.json. Labels independent of scores, no second annotator. |
| Scale | All three sizes executed | PERFORMANCE.md and evidence/performance.csv. Structured CPU workflow only. |
| Boosting and NER | Smoke verified | evidence/optional.json, verify_optional.py. Small classification and entity fixtures only. |
| Interview walkthrough | Executed | Eleven stages, PDF download and mobile view. Two separate lexical smoke checks missed. |
| Render | Live API and two Edge journeys passed | DEPLOYMENT_STATUS.md. Free, temporary filesystem. |
| Compose | Both services healthy with cached dependencies | Fresh local pip hash mismatch. Clean Render image build succeeded. |
| Hosted explanations | Verified | Exact empirical Shapley calculation for up to six fields. Larger models use permutation SHAP. |
| Batch and exports | Live | Batch records, drift and five report formats returned successfully. |
| Chunked large ingestion | Live | `src/tables.py`, `tests/test_tables.py`, `PERFORMANCE_32.md`. SHA-256 verified 4 MiB parts, resume and cancellation. |
| Source preservation | Live | Complete source rows are in an account-scoped SQLite table with original row numbers. Analysis uses an explicit deterministic sample. |
| Large-scale scoring | Live | Render completed 170,189 and 250,000-row synthetic queues with 17,019 and 25,000 predictions. |
| Local incremental worker | Live locally | Numeric classification only. 107,229 train, 30,481 validation, 15,460 test, 17,019 predictions. |
| File formats | Live | CSV, XLS, XLSX, JSON and Parquet tests pass with malformed-file and worksheet checks. |
| NLP sentiment and text statistics | Live | Deterministic local lexicon with bounded negation, term evidence, sentiment counts and text-volume statistics. `tests/test_nlp.py` covers the new path. |
| Cleaning controls | Live | React and API expose Mean, Median, Mode, Constant and KNN imputation, IQR, Z-score and MAD audits, clipping, case folding and empty-column handling. |
| Windows launcher | Live | `run.bat` delegates to the existing `start.ps1` after setup. |
| 3.2.1 release evidence | Live | `IMPLEMENTATION_AUDIT_32.md`, `TEST_EXECUTION_REPORT_32.md`, the 39-page handbook and the allowlisted 190-file ZIP. |

## Historical 3.0 baseline


Audited the 2.0 tree against the requested work. SOURCE_AUDIT.md lists the Python modules and test definitions before edits. checkpoint-2.0.zip is a separate local rollback copy. Status applies to the named scope only. A passing workflow does not certify every configuration.

| Scope | 2.0 | 3.0 | Evidence and remaining work |
|---|---|---|---|
| Imports and immutable data | Partial | Implemented for supported tables | src/loader.py, src/routes.py, test_loader, test_formats. Streamlit retains richer sheet controls. |
| Shared project and revision | Read-only React | Implemented for React | web/Studio.tsx, src/routes.py, test_journey, test_edge. Revisions can fork. Streamlit remains independent. |
| Quality, statistics, features | Streamlit | Partial | test_cleaning, test_feature_engineering, ui/eda.py, Studio.tsx. More interactive charts and advanced cleaners in fallback. |
| Stateful supervisor | Basic fallback | Partial | src/workflow.py, test_supervisor, test_journey. Conditional plans and stateful execution, permissions by fixed role, no independent LLM planners or forcible task interruption. |
| NLP | Basic fallback | Partial | src/nlp_keywords.py, src/rag.py, test_nlp. MiniLM tested separately. Optional spaCy English model untested. Intent requires real labels. |
| Persistent retrieval | Basic fallback | Implemented locally | src/rag.py, test_account, test_relevance. Versioned chunks, BM25, cosine, RRF and term reranking. Removal affects the new revision only. Answers extract sources. |
| Hyperparameter search | Missing | Implemented core | src/advanced.py, src/automl.py, test_journey. Trials, pruning and inner folds. Optional boosting packages untested. |
| Training jobs | Missing | Partial | src/routes.py. One worker and cooperative cancellation. Running estimator calls cannot be preempted. No durable job queue. |
| SHAP | Missing | Implemented sampled | src/advanced.py, test_shap, Studio.tsx. Permutation explainer uses original columns. Global summary limited to ten cases. |
| Diagnostics | Partial | Partial | src/routes.py, ui/automl.py. Calibration, permutation, partial dependence, holdout errors. Learning curves only for independent rows. Extended controls lack full browser coverage. |
| Action policies | Basic fallback | Partial | src/policy.py, src/workflow.py, test_journey, test_options. Context stratification, budget, eligibility, scenario value and intervals. No capacity allocation or learned contextual policy. |
| Causal experiments | Missing | Implemented for randomized difference in means | src/advanced.py, samples/randomized.csv, test_experiment. No automatic causal identification or observational uplift. |
| Copilot | Basic fallback | Partial | src/workflow.py, test_edge. Rule routing, cited excerpts and revision history. No open-ended autonomous planning. |
| GenAI quality | Missing | Partial | src/laboratory.py, test_relevance, test_journey. Deterministic references, exact source and routing checks. No external judge, comprehensive hallucination defense or billing telemetry. |
| QA | Partial | Partial | src/laboratory.py, test_journey, test_edge. Restricted pytest suites, export and saved runs. Browser requires Edge. No complete coverage or trend analytics. |
| Identity and authorization | Missing | Implemented for local API | src/access.py, api.py, test_account, test_journey, test_real_restart. Sessions, ownership, limited admin, audit and process-local limits. No SSO or shared teams. |
| Sensitive data | Heuristics | Partial | src/discovery.py, src/routes.py. Masked previews only. Owner exports may include all data. |
| Model lifecycle | Partial | Partial | src/vault.py, src/routes.py, test_registry, test_journey. Manual promotion, snapshot rollback, KS/TV and reviewed alerts. No automated production rollout. |
| Six domain walks | Synthetic | Verified | demo.py, verify_demo.py. Grouped models, cases, text evidence, human-review example, reports. |
| React experience | Dashboard only | Partial | web/Studio.tsx, web_test.py. Desktop and mobile workflow exercised. Navigation search and queue filter, no full content search or complete accessibility audit. |
| Packaging | 2.0 archive | Local release | release.py, handbook.py, setup.ps1, test.ps1. Docker engine unavailable. No live external AI requests. |

The 3.0 baseline above is historical. The 3.1 rows supersede the prior spaCy and optional boosting verification status. Test cases for this build are listed in TEST_CASES_31.csv.
