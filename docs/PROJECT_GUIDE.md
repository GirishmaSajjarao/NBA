# NEXTGEN AI 4.0 Project Guide

This is the consolidated operational and technical guide for the verified NEXTGEN AI 4.0 foundation. The authoritative test result remains in TEST_REPORT.md. Synthetic fixtures live under sample_data/.

## 4.0 master-prompt gap status

| Requirement | Classification | Evidence or boundary |
|---|---|---|
| Universal upload and reliable processing | Already implemented and verified | CSV, XLS, XLSX, JSON and Parquet stored-table ingestion; SHA-256 chunking, resume, cancellation, full-source SQLite scan, pagination and account isolation are covered by `tests/test_tables.py`. Hosted limits are explicit: 110 MiB, 250,000 rows, 200 columns and a reproducible analysis sample. |
| Dataset understanding and task discovery | Implemented and verified | Schema roles, sensitive-field masking, targets and evidence-backed task suitability are returned by `/project`; task assessments are downloadable. |
| Connected supervised ML training | Implemented and verified | Discovered classification, regression, forecasting and next-event configurations now feed the existing background AutoML worker through `/train-task`; candidate activation remains approval-gated. |
| Denial, churn and collection prediction | Implemented where supported | Semantic task families are inferred from actual target names; they use real classification or chronological regression models only when the dataset has a suitable observed target. |
| Next-step prediction | Implemented where supported | Requires repeated entity IDs, time ordering and an action/stage/event field; sequence training refuses incomplete histories. |
| Anomaly detection and segmentation | Implemented and verified | Discovered numeric anomaly and usable-field segmentation tasks fit real IsolationForest and KMeans models with bounded, disclosed previews. |
| Stage outputs and reuse | Implemented and verified | NLP, retrieval, SHAP, diagnostics, monitoring, simulation, effect, record, QA and discovered-model outputs are persisted as revision artifacts with JSON downloads; raw, cleaned and task exports are available. |
| Next Best Action traceability | Already implemented and verified | Recommendations use model predictions, probabilities, historical cases, policy rules, utility and human-review state; no rule is presented as a guarantee. |
| Premium responsive UI and branding | Partially implemented | React Studio has responsive dark/light layouts, charts, accessible states and a consistent NEXTGEN AI logo. A separate imagery-heavy marketing landing page is intentionally not included in the authenticated workbench. |
| External Gemini and optional providers | Implemented but provider-dependent | Structured calls, health, timeout/rate handling and local fallback are tested; no live credential is committed or exercised in CI. |
| Durable production persistence | Partially implemented | Signed SQLite revisions and restart tests pass locally; free Render storage remains ephemeral and is documented. |
| Complete browser and hosted verification | Implemented and verified for the existing journey | API and browser verification scripts remain; final run results are recorded in TEST_REPORT.md. |

---

## Source: API_DOCUMENTATION

# FastAPI reference
The local API and production React assets share http://127.0.0.1:8020. See /docs for request schemas. Use a cookie-preserving client. Registration at POST /auth/register accepts name and password. POST /auth/login creates the HTTP-only session. GET /me returns the authenticated principal. POST /auth/logout revokes the session.

GET /samples and GET /versions list available synthetic names and owned revisions. Synthetic fixtures live only under `sample_data/` and are labeled examples, never user data. POST /import accepts multipart workspace plus a file or sample. Include sheet as a zero-based index for workbooks. POST /document accepts workspace, version, file, size and overlap. POST /batch scores a file using the activated pipeline.

Send workspace and version in JSON to /overview and /project. Use /train with approved set to true and a validated objective. Poll POST /job/{id}. Request cooperative cancellation by adding ?cancel=true. An accepted candidate remains inactive. To activate it use POST /run with the candidate revision, op activate and approved true.

POST /run performs allowlisted operations. Mutations return a new version. Update the client selection before the next call. Supported operations include agents, index, search, decide, policy, review, ask, explain via shap, simulate, compare and monitor. A rollback copies the chosen snapshot. /report returns an execution ZIP or a selected latest QA export. GET /audit and restricted test execution require administrative privileges.

Earlier read-only /ask, /investigate and /predict routes remain protected companion interfaces. They do not write revisions. Prefer /run and /batch for durable results. An unknown revision returns 404 and missing authentication returns 401. Check error details for invalid configuration.

## 3.1 endpoints
Authenticated POST /guided/start creates a fresh synthetic workspace. POST /guided/step takes workspace, version, expected stage and explicit approval where applicable. POST /dossier?index=0 reads the selected decision. POST /provider/health sends a short probe only when configured. POST /plan takes workspace, version and goal with question, record index and consent. The result is a saved revision with the run trace. Review it through /project.


---

## Source: ARCHITECTURE

# System architecture

NEXTGEN AI is a same-origin React and FastAPI decision-intelligence workbench. The React client calls protected FastAPI routes, and every project operation resolves through the authenticated account and selected revision. The architecture is designed for auditable synthetic demonstrations and controlled local use.

## Request and identity flow

`web/main.tsx` serves the compiled client. `api.py` registers authentication and protected project routes before serving `web/dist`. `src/access.py` validates password hashes, sessions, account identifiers and role checks. A request-scoped principal selects an account directory. Workspace and revision identifiers are resolved inside that account directory, so a user-supplied revision cannot select another account.

## Application components

- `web/Studio.tsx` owns navigation, data quality, NLP, model jobs, decisions, reviews, diagnostics, agent traces and reports.
- `src/routes.py` validates application operations and creates immutable revisions for mutations.
- `src/loader.py`, `src/discovery.py`, `src/cleaning.py` and `src/profiling.py` implement ingestion, role inference, quality analysis and exploratory cleaning.
- `src/automl.py`, `src/feature_engineering.py`, `src/model_evaluation.py` and `src/advanced.py` implement leakage-safe training, evaluation, optimization and explanations.
- `src/rag.py`, `src/intelligence.py` and `src/nlp_keywords.py` implement source-preserving retrieval, text analysis and grounded evidence.
- `src/workflow.py`, `src/agents.py` and `src/orchestrator.py` implement bounded tool execution and revision checkpoints.
- `src/recommendation_engine.py`, `src/policy.py` and `src/batch_predict.py` implement eligibility, utility ranking, batch inference and review flags.
- `src/exporter.py` and `src/printing.py` create private reports and QA exports.

## Data model and persistence

SQLite stores account identity, a compressed signed project state and revision metadata. A revision contains source and exploratory frames, schema roles, fitted pipelines, pending rows, policy settings, decisions, reviews, retrieval indexes and workflow events. Editing creates a new revision. Restoring an earlier snapshot creates a branch. Account-owned stored tables preserve source rows, hashes and original row numbers for large-table workflows.

## Guided execution and approvals

The guided demo creates synthetic healthcare revenue-cycle data and advances through discovery, cleaning, NLP, feature engineering, AutoML, retrieval, agents, policy decisions, explanation, human review and evaluation. Stage transitions validate the expected stage. Training, activation, policy generation and human review require explicit approval. The server records each result as a new revision.

## Agent orchestration

The supervisor builds a finite plan from confirmed roles, the request and the available model. A fixed role-to-tool mapping controls callable operations. Each trace records dataset ID, execution ID, timestamps, attempt number, evidence and duration. Read-only failures permit one retry. Training and generation failures are not retried automatically. A cooperative deadline is checked between tasks, and the workflow cannot interrupt an estimator already running. No agent can execute arbitrary commands.

## Next Best Action dossier

The dossier joins the selected record, current model version, policy eligibility, historical examples, retrieved document chunks, model explanation, utility ranking and human-review state. Current document matches are separated from historical authorized ranking. Similarity and observational success do not establish causal effect. Unavailable quantities are labeled explicitly.

## Deployment boundaries

Local startup uses `start.ps1` for FastAPI on port 8020 and the preserved Streamlit legacy interface on port 8520. Docker Compose uses named volumes and loopback ports. Render runs the Docker image with one Uvicorn worker and a health check at `/healthz`. The free Render service has no durable disk, so accounts and project state can disappear after replacement. The hosted service is for synthetic demonstrations until durable private storage, monitoring and stronger worker isolation are configured.

## Operational trade-offs

A single background worker limits concurrent fits. Job status and cancellation are process-local, and cancellation cannot preempt an active estimator. Full snapshots favor reliable rollback over low disk usage. The optional provider path is bounded and falls back locally when credentials are absent. The system does not include SSO, automatic production rollout or a general user-authored formula language.

The final handbook contains the architecture flow diagrams. No separate versioned architecture PDF is required for runtime operation.


---

## Source: DATA_PIPELINE

# Data pipeline
Upload Dataset and Batch Prediction share src/loader.py. CSV detection handles UTF BOMs, UTF-8 and Latin-1 fallback. Review the delimiter, header and encoding. Workbook selection reads worksheet dimensions and suggests a header from populated rows. JSON accepts a flat array of objects. Parquet uses PyArrow metadata checks. Default maximums are 25 MiB, 100,000 rows, 500 fields and four million cells. Use simple unique field names.

## Profiling
Role inference considers dtype, name, uniqueness, parseability and phrase length. Heuristic confidence does not measure statistical certainty. Sensitive-name and sampled pattern checks are incomplete. Confirm roles before exploring. Changing roles ingests a fresh revision. Target hints never establish prediction timing.

## Quality
Quality = 100 × (1 - missing cells / all cells) × (1 - duplicate rows / all rows). Exact duplicates count after the first occurrence. A perfectly populated dataset can still be invalid. Review ranges and semantic consistency independently.
Preview cleaning before applying. Re-run preview after changing controls. Clipping supports IQR fences, standard deviation and scaled median absolute deviation. KNN is limited to 5,000 rows. Isolation Forest highlights unusual numeric rows for inspection. Undo restores the original. Cleaning affects exploration only.

## Analysis
Explore numeric relationships, categorical frequencies with Wilson intervals, time gaps and text lengths. The selected sample limits chart and summary calculations. Pearson measures linear association. Welch compares two independent means. ANOVA compares group means under variance assumptions. Check chi-square expected counts and control for repeated tests before drawing conclusions.


---

## Source: DEPLOYMENT_GUIDE

# Hosted demo
See DEPLOYMENT_STATUS.md for the public URL, live verification and free hosting constraints.

# Windows and Docker
Run setup.ps1 in the project root. The preferred runtime is Python 3.11 installed via uv. An alternative uses py -3.11. The .nextgen environment is local to this directory. Run start.ps1 and visit http://127.0.0.1:8020. The legacy Streamlit service listens on 8520. Run stop.ps1 before relocating the project. Logs are stored under storage.

## Optional features
The prebuilt frontend runs without Node. To rebuild install Node, open web, run npm ci followed by npx vite build, then return to the project root. The optional CPU semantic path can be installed in PowerShell as follows.

    uv pip install --python .nextgen\Scripts\python.exe sentence-transformers --torch-backend cpu
    .\.nextgen\Scripts\python.exe download_model.py

The download populates storage/minilm. The archive excludes weights. Build the MiniLM index under Knowledge. TF-IDF and BM25 work without the download. Other optional packages are listed in requirements-ai.txt. For English entities install spaCy then run python -m spacy download en_core_web_sm using the project interpreter. Install requirements-browser.txt for the Edge test. Browser tests use a temporary server and disposable accounts.

## Administration
Create a normal account first. The local operator may promote an existing account using the command below, replacing ACCOUNT with its name. The account must sign in again. To revoke admin access use user instead of admin.

    .\.nextgen\Scripts\python.exe -m src.access ACCOUNT admin

By default, copy the complete storage/accounts3 directory for backup. The legacy location is storage/v2. Setting NEXTGEN_HOME puts accounts3 under that chosen root. Keep these paths private. Never load someone else's database and signing keys.

## Containers
Use Docker Desktop Linux containers and docker compose up --build. Both services use a named volume and loopback ports. Run docker compose down without removing volumes. Do not run native and container services on the same ports. Docker launch was not verified. For network deployments separate the unauthenticated legacy service, enforce TLS, trusted hosts and proxy limits, and review backups, privacy, tenant controls and worker isolation first.

## Reproducing the optional 3.1 checks
Use the same project Python environment for optional dependencies. Install XGBoost, LightGBM, CatBoost and spaCy 3.8 with its matching en_core_web_sm model. The recorded versions and three-fold metrics are in evidence/optional.json. Run verify_optional.py for the classification and entity tests. Use requirements-browser.txt and Edge for interview_test.py. To regenerate the release run release.py after creating the evidence and screenshots.

The Compose project supports APP_PORT and STUDIO_PORT overrides. The local Docker attempt on ports 18031 and 18531 failed while unpacking an image. The native services remain the verified deployment.


---

## Source: DEPLOYMENT_STATUS

# Version 3.2.1
The stored dataset section in this guide supersedes the direct upload limits below for the React file picker. The following record is historical.

# Deployment and verification
The hosted demo uses the NBA main branch, a Docker image, one Uvicorn worker on port 10000 and /healthz. This check opens the account database and verifies that the frontend exists. Only the platform's external hostname and loopback hosts are trusted. Use HTTPS. Streamlit stays local.

## Public verification on 21 December 2026

Render deployed commit `086d6dc7df1020d772de2f50809eb24838fe64a9` from the existing NBA `main` branch as release `v3.2.1`. The deployment completed successfully and `/healthz` returned HTTP 200 with `{"status":"ok"}`.

The hosted API journey passed registration, login, workspace isolation, synthetic upload, cleaning, NLP insights, all guided stages, agent planning, the NBA dossier, human review, QA, PDF, XLSX, JSON, CSV and ZIP reports, batch scoring, monitoring and logout. The live browser checks passed registration validation, email login, username login, desktop and mobile layout, and the 50,000-row paginated source-table preview.

The local suite for this release passed 81 tests with 0 failures and 0 errors. Three SHAP dependency deprecation warnings were emitted. No real or confidential data was used.

Free hosting is a disposable demonstration. Accounts, sessions, datasets, models and history use the instance filesystem and can disappear after replacement or restart. Never upload real healthcare or personal records. Keep the synthetic sample small. The upload limit is 5 MiB and the table limit is 5000 rows. SHAP, optimization and concurrent training may exceed available memory. Optional downloaded encoders and hosted provider secrets are absent by default. Administrative test execution requires an administrator.

Local Compose uses its own named volume for persistence. Run docker compose up --build and verify http://127.0.0.1:8020/healthz. For production use durable private storage, operational monitoring and access restrictions before accepting any real data.

## Public verification on 19 December 2026
Render deployed the Dockerfile from GirishmaSajjarao/NBA main at https://nextgen-ai-nba.onrender.com. The tested application commit was 349cb60. GitHub Actions run 50471855817 passed. No paid disk was attached.

The public readiness endpoint returned 200. Unauthenticated access to versions returned 401. A second synthetic account could not read the first account's revision. verify_hosted.py uploaded a synthetic CSV and checked descriptive statistics, correlations, cleaning and keyword extraction. It exercised all eleven guided stages, including feature transformations in the model pipeline, three requested Optuna trials, policy retrieval, supervisor tools, ranking, exact small-model SHAP, human approval and QA. The dossier returned historical examples and policy evidence. The API returned PDF, XLSX, JSON, CSV and ZIP reports. Batch scoring produced records and monitoring returned feature drift. These checks confirm execution. They do not establish model quality on real claims.

Edge completed both interview_test.run and web_test.journey on the public URL, including mobile layout, a QA PDF download, activation and review. The synthetic demonstration's own relevance checks remain distinct from the automated suite. A completed walkthrough does not imply every retrieval query passed.

## Local verification
The fresh local pip build rejected a dependency hash mismatch. Integrity checks remained enabled. Both Compose services passed health checks using the existing NEXTGEN dependency image with the committed application source and pip check. The guided browser journey passed and the dashboard retained the session and project after a container restart. Render independently built the committed Dockerfile from scratch.

## Recheck a deployment
Run python verify_hosted.py https://nextgen-ai-nba.onrender.com from the repository root. This creates two disposable accounts with randomly generated credentials and writes synthetic data. Run the Edge walkthrough with python -c "import interview_test; interview_test.run('https://nextgen-ai-nba.onrender.com')" on Windows with requirements-browser.txt installed and a screenshots folder.


---

## Source: EVALUATION

# Retrieval and agent evaluation
## Design and leakage controls
The sealed evaluation contains 108 unique synthetic questions with one explicit reference ID each across 36 claims, support and technical passages. Three phrasings per intent are correlated. The IDs were assigned separately from retrieval results before scoring. They were authored for this exercise and have no independent human adjudication. The corpus is the only input to vector fitting. The separate TSV judgments never enter the index, training features, prompt or similarity function. Source hashes, returned IDs, timings and per-query results are in evidence/retrieval.json. Keep a new blind set for future tuning.

## Ranking at three
Order below is precision, recall, reciprocal rank, normalized discounted gain, top citation accuracy, median and 95th percentile search milliseconds. With one relevant passage precision is capped at one third and recall equals hit rate.
TF-IDF: 0.23765, 0.71296, 0.62654, 0.64903, 0.54630, 1.010 ms and 2.308 ms.
BM25: 0.23765, 0.71296, 0.65123, 0.66733, 0.59259, 1.006 ms and 1.951 ms.
MiniLM: 0.27469, 0.82407, 0.78086, 0.79211, 0.74074, 18.555 ms and 27.284 ms.
Hybrid with MiniLM: 0.27778, 0.83333, 0.77006, 0.78648, 0.71296, 16.612 ms and 22.177 ms.

Hybrid retrieved a relevant passage for 90 queries. MiniLM ranked a relevant passage first more often. Timing includes per-query vectorization and search, excluding initial model loading and indexing. These measurements are not directly comparable to the old five-query benchmark.

## Grounding and routing
Exact top-excerpt attribution and citation JSON schema checks passed for all nonempty responses. Counts were 105, 105, 96 and 106 respectively. Citation accuracy above counts an abstention as a miss. Exact copying can faithfully quote an irrelevant source. It is not a test of free-form LLM factuality. Local supervisor routing completed 18 of 18 reference tasks. Twelve of twelve deliberately invalid structured calls from a simulated provider were rejected. These probes test authorization and argument validation under injection, not how often a live LLM accepts adversarial text. The cases and latencies are in evidence/agents.json.

## Reproduction
Run python -m src.evaluation31 with the optional MiniLM weights, python evaluate_agents.py and python verify_optional.py. The guided QA run also performs separate five-query smoke checks. In the walkthrough 15 of 17 checks passed. The lexical route misses paraphrases without matching terms. Inspect the failures in the downloaded QA report. No external judge or live provider quality score is claimed.


---

## Source: FEATURE_MATRIX

# NEXTGEN AI completion matrix

| Capability | Status | Evidence or boundary |
|---|---|---|
| Multi-format ingestion | COMPLETE | CSV, TSV, JSON, XLSX, XLS, XML, Parquet and text loaders plus resumable stored-table ingestion are covered by tests and `INGESTION.md`. |
| Schema discovery and roles | COMPLETE | Dynamic numeric, categorical, text, date, identifier, sensitive and ignore role inference with overrides. |
| Cleaning and quality | COMPLETE | Missing-value methods, duplicate removal, case folding, empty-column handling, IQR, Z-score and MAD audits with before and after profiles. |
| EDA and statistics | PARTIAL | Profiles, distributions, correlations, missingness and randomized-effect checks exist. A general drag-and-drop analytics builder is not included. |
| Feature engineering | PARTIAL | Date, numeric, categorical, text, frequency and quantile transformations are leakage-safe. A user-authored formula language is not included. |
| NLP intelligence | COMPLETE | TF-IDF n-grams preserve negation, deterministic sentiment and text-volume statistics are available, and optional spaCy NER is supported. |
| Target and sequence discovery | COMPLETE | Candidate outcomes, leakage hints, confirmation, entity-time features and future-event labels are implemented. |
| Universal task discovery | COMPLETE | Every imported table receives deterministic, evidence-backed suitability assessments for forecasting, anomaly detection, segmentation, text intelligence and next-step analysis. Reasons, evidence, blockers and task-assessment JSON export are shown before training; no model result is fabricated. |
| AutoML and optimization | COMPLETE | Fold-specific preprocessing, group or time splits, deterministic seeds, model comparison, optional Optuna trials and a 50,000-row training guard. |
| Retrieval and grounding | COMPLETE | Source-preserving chunks, TF-IDF, BM25, optional MiniLM, hybrid ranking, source filters and cited answer assembly. |
| Bounded agents | COMPLETE | Supervisor routing, finite tool plans, shared revision state, validation, retries, structured traces and approval gates. |
| Next Best Action | COMPLETE | Current state, prediction, alternatives, historical examples, policy evidence, explanations, utility and review state. |
| Human review | COMPLETE | Approve, reject and edit actions persist reviewer, comments, taken action and observed outcome. |
| Authentication and isolation | COMPLETE | Registration, username or email login, secure password hashing, sessions, ownership and workspace isolation. |
| Reports and exports | COMPLETE | QA-gated CSV, XLSX, JSON, PDF and private ZIP exports. |
| Persistence | PARTIAL | Versioned SQLite-backed persistence and restart tests pass locally. Free Render storage is ephemeral. |
| Evaluation and QA | COMPLETE | Retrieval, model, leakage, NLP, agent, security, performance and browser checks are represented in the suite and QA laboratory. |
| Scale verification | COMPLETE | 1,000, 10,000, 50,000, 170,189 and 250,000-row synthetic ingestion and scoring runs are recorded in `PERFORMANCE.md`. |
| Guided interview demo | COMPLETE | Synthetic healthcare revenue-cycle workflow uses actual discovery, cleaning, NLP, AutoML, RAG, agents, NBA, review and QA routes. |
| Production hosting | PARTIAL | Render health, authentication, uploads, large-table scoring and desktop/mobile checks passed. Free-plan sleep and ephemeral storage remain constraints. |

The matrix distinguishes verified behavior from optional or deferred capabilities. No provider key, model cache, fabricated metric or unfinished module is included.


---

## Source: FIVE_MINUTE_DEMO

# Five-minute interview demonstration

## 0:00 to 0:45 - Frame the decision
Sign in at http://127.0.0.1:8020 and choose Start Demo. A separate RCM workspace opens with synthetic claim histories and a saved schema. Explain the decision: which pending claims need attention, what evidence supports the next step, and who authorizes it? Confirm the 300 rows and 30 pending outcomes. Use Clean preview. Training still reads original observations.

## 0:45 to 1:45 - Train and approve
Extract keywords to see complaint and documentation phrases. Choose Approve training to run grouped validation and three Optuna trials. Each entity stays within a split. Elapsed time, severity, channel and remarks are available predictors. Historical action is excluded. Inspect the actual winner, holdout macro F1 and baseline. Click Activate winner only if you accept it for this demonstration.

## 1:45 to 2:30 - Retrieve and investigate
Index procedure builds a synthetic procedure and retrieves a relevant passage. Run supervisor shows the actual executed tools and timings. This guided path works offline. For optional model-directed tool selection, open Agents separately after the walkthrough. Never present the offline route as a live model call.

## 2:30 to 3:45 - Choose and explain
Read both draft interventions and their synthetic costs. Approve and rank stages the suggestions for review. Explain decision computes original-field SHAP values. Inspect recommendation shows case features, alternatives, policy text, similar observations, NLP terms and a waterfall. Point out the difference between class probability, cosine similarity, an observed fraction and utility in scenario units. None measures the causal impact of a real intervention.

## 3:45 to 5:00 - Close the review loop
Approve or reject the selected suggestion and optionally add a note. No payer receives anything. Evaluate and report executes local checks and the 108-query lexical benchmark. Discuss missed queries honestly. Download the QA PDF, JSON or project ZIP. Evaluation > Compare MiniLM runs the optional semantic comparison. Reopen an earlier version to demonstrate traceability. First-use numerical compilation can make timing vary.


---

## Source: INGESTION

# NEXTGEN AI 3.2 | Stored datasets

Choose Datasets, select the original file and choose the analysis size. Uploads use secure-context browser SHA-256 (HTTPS or localhost). Files are read in 4 MiB slices. The browser sends an ordered digest manifest, posts binary multipart slices with retries and resumes from the last durable offset when the same account reselects the file with identical settings. Resume requires the same server storage. Pausing an ingest restarts the scan from the verified upload. The client does not estimate completion time.

## Resource limits
The new API reads TABLE_MB (110 MiB), TABLE_ROWS (250000), TABLE_COLUMNS (200) and TABLE_SAMPLE (5000 on Render, 25000 locally). Analysis defaults to 2000 rows. An additional 250000-cell cap limits wide samples. Oversize decoded samples fail explicitly. A worksheet index is zero-based. XLS is capped at 20 MiB. XLSX rejects macros and expansion past 180 MiB. Use flat JSON arrays, flat Parquet or delimited text. Large workbooks and highly compressed files can exhaust free-tier resources. Prefer CSV. The direct /import, /batch and document APIs retain separate small-request guards. Use Datasets and the stored queue for large jobs.

## Processing scope
The source database stores normalized records with one-based original row numbers. Original bytes are verified before decoding, then removed after a successful scan. Keep the original file. The scan counts rows, normalized duplicate records and missing fields. Keyword counts cover the complete source using a sample-derived vocabulary for up to three detected non-sensitive text fields. Schema, privacy flags, invalid-value checks, targets, cleaning, correlations, charts, language analysis, retrieval, model comparison, Optuna, explanations, standard reviews and reports use the displayed deterministic sample. Sensitive-field detection is heuristic. Do not upload confidential records to a public demonstration. Retrieval indexes up to 2000 sample passages plus documents. Batch size for optional local MiniLM encoding is 16. The fitted index is stored with the signed revision.

Training uses the existing group or chronological inner and outer splits. Validation counts are within the training partition. The classifier comparison includes a sparse incremental logistic candidate. Hosted tuning is capped at five trials. Cancellation is cooperative. A completed candidate is saved as a revision. Interrupted AutoML searches must be restarted. Do not train next-event models on partial histories. The stored scoring queue supports tabular models only.

## Scoring and local compute
Activate a model and open Datasets, Actions or Review. Choose missing targets or all rows. Chronological models skip records at or before the training cutoff and invalid timestamps. Scoring reads 512 source records at a time. Resume by choosing the same mode and revision. Queue rows, priority, reviews and the NDJSON download are account-scoped. Use source row numbers to match predictions with the original table. Results on training examples are not holdout metrics.

For larger training jobs run setup.ps1 and start.ps1 on the laptop. Open the loopback dashboard, import the original file and activate a classification model with complete finite numeric predictors. Choose Train local incremental classifier. This separate worker passes through the complete table to fit a scaler, train an SGD classifier and evaluate independent held-out rows. It uses a deterministic grouping key or a chronological boundary. Results and review files stay local. A paused local training run restarts from the source. No local port needs to be exposed. There is no cross-device file synchronization.

## Verification
Run python -m pytest tests -q, python benchmark32.py local and python browser32.py from the repository. The benchmark generates synthetic CSV files in temporary folders. To run a controlled live check supply the HTTPS service URL instead of local and list the required sizes. Only synthetic data should be used. Each run creates a disposable account. Scan RSS is the highest process reading at checkpoints, not a continuous peak or an isolated per-job allocation. Upload time includes checksumming and network transfer. Training time includes polling and activation. Batch duration covers scanning and scoring pending labels. Host and laptop times are not interchangeable.

Render runs one free instance. No persistent disk is attached. Accounts, uploads, partial jobs and results can disappear when the instance is replaced. Incomplete uploads older than a day are cleaned on a subsequent upload by the owner. Completed records are retained with the workspace while storage is available. Download results promptly.

---

## Source: INTERVIEW_GUIDE

# Interview guide
## What can I show live?
Open https://nextgen-ai-nba.onrender.com before the interview so the service can wake. Create a disposable account. Select Start Demo and use the synthetic claims workflow. Explain that a pipeline learns preprocessing inside training folds. Show the validation split, the Optuna trials and the selected model before activation.

## How do I explain one recommendation?
Compare the predicted outcome with the available actions. Show eligibility, historical examples and the retrieved procedure. Utility reflects the configured costs and benefits. Similar cases do not prove an intervention works. Explain why the operator can reject the suggestion, then record a review and download the QA report.

## What did production testing establish?
Two live Edge journeys and a separate API test covered the public dashboard. The small hosted model uses exact interventional SHAP over an empirical background. Its baseline and contributions reconstruct the score. Local Compose retained data after restart. The free Render instance has temporary storage. The default demo runs local tools without a live Gemini credential. Avoid claiming clinical validation, durable cloud storage or live provider performance.

## How do you avoid target leakage?
Define the forecast timestamp first. Remove downstream events and exact target copies. Split by independent entity or time before learning vocabularies, imputers or scaling. For sequences require the training label to be known before validation begins. Column names and correlation alone cannot establish availability.

## Why optimize macro F1?
For each class F1 = 2TP / (2TP + FP + FN). Averaging gives rare classes the same weight as common classes. This may increase error on the majority and does not encode financial cost. Where operational losses are known, choose a metric and threshold on validation data before final testing.

## Why include a baseline?
A constant classifier can achieve high accuracy in an imbalanced sample. Comparing macro F1 to a majority predictor checks whether a model provides useful extra discrimination. A median minimizes absolute error for a constant numeric predictor. Neither baseline guarantees sufficient utility.

## How does retrieval work?
Term frequency captures local emphasis and inverse document frequency lowers the weight of widespread words. Cosine similarity is the normalized dot product. Truncated SVD approximates a term matrix with fewer latent dimensions and can retrieve co-occurring concepts. Sparse overlap remains a weakness for new vocabulary. Measure precision at k and recall against human-labeled relevant passages before operational use.

## What makes an action valid?
Operator authorization and eligibility precede association-based ranking. An observational success fraction conditions on what actually happened. It cannot answer a counterfactual. Randomized assignment or justified causal identification is needed for uplift. Do not use forecast confidence as an intervention success estimate.

## How would you debug an unexpected recommendation?
Capture workflow, revision and model IDs. Inspect missing values, category novelty, class probabilities and mapping restrictions. Compare nearest training inputs and vary one feature at a time. Inspect the holdout error cohort, policy sample size and drift. Preserve original predictions even after a reviewer edits the action.

## What would you change for production?
Use authenticated identities, per-tenant authorization, sandboxed document workers, managed keys and an immutable model artifact service. Move training to monitored jobs with cancellation. Separate feedback by time and audit review selection bias. Require versioned release evaluations, calibration and rollback rehearsals.

## Five-minute explanation
Minute one. The goal is to make decisions auditable when a table may contain actions, events and outcomes. Show the sales dataset, the entity key and the missing outcomes. Describe the observation time.
Minute two. Show inner validation, grouped splits, trial pruning and a separate holdout. Explain why a user approves activation. Compare against the baseline.
Minute three. Select a forecast. Reconcile the SHAP baseline and contributions with its score. Inspect nearby training examples and explain why similarity does not imply causality.
Minute four. Authorize two actions, inspect the eligibility checks and compare outcomes in the simulator. Show how a review preserves the original output.
Minute five. Search a policy, inspect source IDs, run the evaluation and restore an older revision. Discuss the small benchmark and where distributed workers and access governance would be needed.

## Why combine BM25 and embeddings?
Lexical ranking handles exact identifiers while embeddings can recover paraphrases. Reciprocal rank fusion avoids treating their raw scores as commensurate. It still requires independent relevance judgments, because adding a weak ranker can hurt ordering.

## Why use permutation SHAP?
Masking original fields lets the trained pipeline recompute derived variables together. The mean score over background rows defines the baseline. A feature receives its average marginal contribution across sampled orderings. The explanation is conditional on the chosen background and may evaluate unrealistic correlated combinations. The sum check verifies arithmetic only.

## How does 3.1 prevent a planner from inventing evidence?
Each planning turn offers only available read-only tools. The server validates the call and executes it inside the authenticated revision. Only completed tool IDs can appear in the final answer. The response is assembled from those returned fields. A simulated malicious call is rejected before dispatch. The live provider was not evaluated.

## Why did hybrid retrieval have higher recall but lower MRR than MiniLM?
Rank fusion can rescue a passage just outside the semantic top three. An exact keyword match can also move a weaker source above the correct one. Report both top citation accuracy and coverage. Validate with fresh labels before choosing weights.

## How did you test scale?
Use a fresh process for each size, record working set and separate processing, fitting and inference. Explain the five-batch median and reduced candidate count at 50,000 rows. Demonstrate the top-three selection optimization and its equivalence check. See FIVE_MINUTE_DEMO.md for the live sequence.


---

## Source: ML_PIPELINE

# Machine learning
Confirm an objective, outcome and predictors known at the observation time. Choose entity for repeated subjects, or time for forecasting. A time key takes precedence. Historical action classification estimates what people did. Next event shifts labels within each entity and reserves its final event for inference. Resolve ties and check available history first.

## Isolation
A model sees rows with observed labels only. Exact copies of the outcome are rejected. One-to-one mappings and nearly identical numeric predictors trigger warnings. Human review of availability is essential. Fold clones independently learn numeric medians, scales, category encodings and vocabularies. Inference applies the stored pipeline unchanged. Signed log values preserve negative signs. One-hot features handle unseen categories. Optional frequency features and quantile bins must be selected before training.

## Search
The bounded sklearn search includes regularized and tree models. Dense candidates are restricted on wide inputs. Training uses a fixed seed and a soft clock checked between candidates. Failure of a candidate can be recorded while the search continues. Training is synchronous. A running fit may exceed the time budget. No model is automatically deployed by default.

## Scoring
Prefer a complete matching schema. Explicit partial mode can impute missing predictors and forces review. Batch records with unseen categories or invalid converted values are flagged. Input IDs use source indices per workflow. Preserve the run identifier alongside them. Review candidate labels separately before reimporting. Never treat a predicted outcome as an observed label.

## Optuna extension
The supervisor submits one job at a time. TPE chooses family, regularization or tree depth and size within the configured ranges. Median pruning uses intermediate inner-fold scores. Every trial clones the complete preprocessing pipeline. The best completed trial competes with the regular candidate list. The holdout is evaluated after validation selection. Repeated manual tuning against displayed test results can still bias evaluation. Cancellation, memory and clock checks are cooperative. The process is not a hardened resource sandbox.


---

## Source: MODEL_EVALUATION

# Evaluation and monitoring
Random independent rows reserve 25% for testing with stratification for classification. Group splits reserve approximately 20% of entities. Chronological splits reserve later distinct times and purge overlapping label periods. Inside the training partition use three folds when supported, otherwise an inner holdout respecting the configured split. Keep the test set out of candidate selection.

Macro F1 averages class-level harmonic means of precision and recall. MAE averages absolute errors in target units. Compare against majority-class or training-median predictions. Weak results require review. Holdout accuracy by maximum-probability bin diagnoses calibration without correcting it. Inspect small bins carefully.

Permutation importance measures validation score degradation on a bounded holdout subset. Local sensitivity replaces one field with its training median or mode. The displayed difference uses the original predicted-class probability, agreement for a label-only classifier or numeric prediction. Correlated inputs can mask effects. These explanations are model associations.

Numeric drift uses two-sample Kolmogorov-Smirnov distance greater than 0.1 and p below 0.05. Other columns use total variation greater than 0.2. Missing values are excluded. The thresholds are investigation defaults without multiple-testing correction. Inspect shift, label timing and reviewed error before authorizing retraining. Selected review cases are rarely representative.

## Sampled SHAP
Permutation SHAP uses up to 24 training rows as background, with the selected row and up to nine holdout examples for the summary. A numeric code identifies each original field value for masking. The score wrapper restores typed fields before calling the complete pipeline. Classification uses the selected class probability where available, otherwise class agreement. Regression uses the numerical output. The waterfall and contribution distribution describe this sample only.


---

## Source: NBA_ENGINE

# Next Best Action
Predictions describe historical labels. Interventions require a separate authorization step. Without an active model, rules request missing information or outcome collection. Forecasts without approved options route to review. Stored decisions retain the source state, prediction, workflow and model identifiers, term evidence, neighbors, alternatives, rationale and limitations.

## Permitted actions
Each policy specifies a forecast label, historical action name, instruction, order, optional exact input condition and optional cost, budget and benefit. A missing required cost fails an active budget check. Eligibility is evaluated before ranking. The optional context field restricts history to an exact match on a low-cardinality predictor. Only rows from the training reference are used. Re-authorize and regenerate after edits.

## Evidence and ranking
Nearest training rows use cosine similarity in the fitted feature space, limited to 5,000 reference rows. Class probability, neighbor similarity, observed outcome fraction and utility are distinct. Wilson intervals describe the binomial sampling uncertainty under independent observations. Repeated entities can invalidate that approximation.

Lower operator order wins. Ties compare historical fractions for options with at least ten known outcomes. When all eligible options also have costs and benefits, tie-breaking uses observed fraction times stated benefit minus cost. Sparse ties fall back to operator list order. Scenario utility is conditional on operator inputs and descriptive rates. It is neither calibrated success probability nor incremental value.

## Separate randomized exercise
In Exploration choose treatment and outcome from randomized.csv. The generator randomizes 3,000 assignments, with effect +3 above severity 0.5 and -1 otherwise. The population mean effect is 1. The difference between treated and untreated sample means estimates the average effect with a large-sample 95 percent interval based on independent arms. Confirm randomization, consistency, no interference, independent units and nonselective observation. The ordinary domain files do not support causal conclusions.


---

## Source: NLP_PIPELINE

# Language processing
Confirm free-text fields. English normalization lowercases, expands contracted negation, extracts words and preserves selected negative terms during stop-word removal. WordNet lemmatization is used when its corpus is installed. No automatic corpus download occurs.

The keyword explorer ranks unigrams through trigrams by mean TF-IDF and supplies counts, document frequency and example rows. Confirm context manually. K-means groups up to 3,000 remarks by sparse document vectors. Top centroid terms describe a cluster without assigning business intent. Optional VADER is appropriate only for English opinion text after validation.

For supervised text prediction include text in the confirmed predictors. The training vocabulary is learned separately inside each fold. Document length and word counts complement the sparse features. Unknown terms have no trained weight. The knowledge search uses a separate corpus and cannot change the model.

## React language tools
Build the Knowledge index before clustering. MiniLM provides optional CPU vectors. K-means clusters indexed passages and cosine nearest-neighbor distance below 0.08 flags a possible duplicate. Verify flags manually. The optional English spaCy model extracts entities from up to 300 remarks. Supervised intent classification uses confirmed labels and the text feature pipeline.


---

## Source: PERFORMANCE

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


---

## Source: PROJECT_AUDIT

# Project audit and source inventory

Audit date: 21 December 2026. This report describes the current source tree and verified behavior. Historical 2.0 and 3.0 checkpoints are not treated as production dependencies.

## Current architecture inventory

The production entry points are `api.py` for FastAPI and `app.py` for the preserved local Streamlit interface. React source is under `web/`, compiled assets are under `web/dist/`, domain logic is under `src/`, Streamlit views are under `ui/`, tests are under `tests/`, synthetic fixtures are under `sample_data/`, and retrieval and agent evidence is under `evaluation/` and `evidence/`.

The core domains are loader and stored-table ingestion, discovery and profiling, cleaning, feature engineering, sequence and target detection, AutoML, model evaluation, explainability, NLP, retrieval, bounded agents, recommendations, policy eligibility, human review, exports, access control and persistence. The authoritative architecture is `ARCHITECTURE.md`. The feature status matrix is `FEATURE_MATRIX.md`.

## Verification completed

- The full Windows suite passed 84 tests with zero failures and zero errors in 217.42 seconds after the universal task-discovery increment. Three SHAP dependency deprecation warnings were emitted.
- The React production client builds with Vite.
- The hosted API journey passed health, registration, login, workspace isolation, upload, cleaning, NLP, all guided stages, agents, NBA dossier, human review, QA, report exports, batch scoring, monitoring and logout.
- Browser checks passed mobile registration, email login, username login, desktop and mobile layout, and 50,000-row paginated source-table preview.
- The existing Render service is live and `/healthz` returns `{"status":"ok"}`.
- Imported tables now receive evidence-backed suitability assessments for forecasting, anomaly detection, segmentation, text intelligence and next-step analysis, with downloadable task and table outputs.

## Security and data boundaries

Passwords use secure hashes. Sessions, account ownership, workspace selection and revision access are validated by the API. Sensitive previews are masked heuristically, not guaranteed de-identification. No credentials, model caches, user databases or confidential datasets belong in the repository. The free Render service has ephemeral storage and is suitable only for synthetic demonstrations without durable storage and operational controls.

## Historical audit conclusions

The earlier source audit identified missing authentication, unbounded legacy coordination, synchronous fitting, full in-memory reports and weak promotion controls. The current tree adds account-scoped snapshots, approval-gated workflows, bounded retrieval and agent tools, Optuna, SHAP, source-preserving tables, human review, monitoring, QA and release validation. The original checkpoint archives and numbered audit documents are not required to run the current application.

## Remaining limitations

Live hosted Gemini evaluation requires a separately configured secret and was intentionally not exercised in the public deployment. SSO, a general formula editor, durable free-plan storage, automatic model rollout, a complete accessibility certification and an independent penetration test remain outside the verified release. Optional MiniLM, XGBoost, LightGBM, CatBoost and spaCy paths require their own packages and models.


---

## Source: PROVIDER

# Gemini and local planning
Provider credentials are server-only. Set GEMINI_API_KEY in a trusted server environment and restart the process. GOOGLE_API_KEY is a fallback for the supervisor. GEMINI_MODEL can select a compatible Gemini model. The configured default is gemini-2.5-flash. Check availability for the account. Do not embed secrets in source, logs or browser inputs. See https://ai.google.dev/gemini-api/docs/function-calling for the provider protocol.

Agents > Check Gemini health issues a minimal generation request if configured. No user data is needed. Run analysis uses local tools until explicit consent is granted for that request. Review the question, project summaries, labels, policy excerpts and action evidence before granting consent. Keep private data local. Health checks and analysis may incur provider charges.

## Tool contract
A Pydantic goal selects a question, record index and consent. The supervisor declares available read-only functions. The provider selects a single function per turn. The server validates its name and arguments, executes it on the selected revision, stores evidence and returns a function response in the same conversation. Completed tools are removed. The finish function can select only references already present in the shared state. The final findings consist of server-computed evidence. No arbitrary code, generated factual claim or write request from a model is executed.

The budget is five turns with a 45-second check between turns. Each request has a three-second connect timeout and nine-second read timeout. One retry is allowed for transient failures. Long rate-limit delays end the remote path and trigger local recovery. Usage metadata is recorded only when supplied. Each tool trace records attempt, source where applicable, status and duration. Model selection cannot bypass human approval gates. Tests simulate protocol responses, invalid arguments, rate limits and timeouts. A live credential was unavailable during verification.


---

## Source: RAG_PIPELINE

# Knowledge retrieval
In Knowledge, import selectable PDF, DOCX paragraphs or UTF-8 text. Chunk size accepts 100 to 3,000 characters with at most half overlap. Re-uploading a name increments its document version. Deleting a source rebuilds the current index. Historic revisions and their citations remain accessible to the owner. There is no secure erasure across snapshots.

## Index and scoring
Up to 2,000 document chunks plus 2,000 other passages are indexed. Text is represented with unigram and bigram TF-IDF. The BM25 implementation uses k1 of 1.2, b of 0.75 and positive smoothed IDF. Semantic mode uses normalized all-MiniLM-L6-v2 embeddings on CPU. Model loading is offline, cached per process. The sparse matrix, counts and optional dense vectors are saved with the project revision. Build the semantic index again after document changes.

Filter by source substring before ranking. Cosine similarity supplies vector scores. Hybrid search combines positive lexical ranks and semantic similarities over 0.32 using reciprocal rank fusion with offset 60. Optional reranking prioritizes unique query term coverage. Top passages are quoted with source IDs. The threshold is heuristic. Matching words can still be irrelevant. No retrieved text executes a tool.

## Evaluation
Five synthetic queries over six references test retrieval at two. Precision divides relevant retrieved items by two. Recall divides by all relevant references. MRR averages reciprocal first relevant rank. Hit rate counts queries with at least one match. NDCG normalizes discounted gain against the ideal ordering. Assess real applications with independently labeled, representative queries.


---

## Source: SECURITY

# Operating boundary
Use on a trusted machine over loopback. The authenticated React API has individual owners. Legacy Streamlit has no access control and uses a separate vault. Never publish either port to an untrusted network. This build does not provide production tenancy, password recovery, MFA, network-level throttling or centralized secrets management.

## Authentication and authorization
Passwords are salted with 16 random bytes and hashed by scrypt with N=32768, r=8 and p=2. Random session secrets are sent in HttpOnly SameSite Strict cookies, secure over HTTPS. Only their SHA-256 digests are stored. Sessions expire after eight hours and logout revokes them. Registration always creates a normal user. A trusted machine operator can grant an admin role offline. Admin grants access to predefined test suites and route audit metadata. It does not grant access to another account's API vault.

Each user ID maps to a separate SQLite file and signing key. The service checks workspace and revision and verifies the HMAC before deserializing internal compressed checkpoints. Protect both files with operating-system permissions. Anyone able to replace both could execute code. Never install a key, model, database or checkpoint from an untrusted party. Backups must protect both the identity database and per-user directories. Data is not encrypted at rest.

## Input and privacy
Heuristic sensitive-field detection masks selected preview columns only. Original values can appear in owner-visible summaries, cases, keyword extraction and reports. Do not use confidential records. Document handling is bounded but lacks a hardened parsing sandbox. Old snapshots may retain deleted content. Static files are limited to the built frontend. No uploaded code is executed. QA commands come from a fixed allowlist. API throttling is in process. Keep provider credentials outside the project. Local React workflows send no content to external language models. Streamlit provider requests require explicit opt-in and per-record consent.


---

## Source: USER_GUIDE

# Five-minute demonstration
## Minute one - import and understand
Create an account on port 8020. In Datasets enter Sales operations, choose demo_sales.csv and import. The generator creates 100 synthetic entities with three dated events each. The last ten entities have no observed outcome. Open Data quality and compare missing cells, duplicates and sample records. Open Features and check the role of remarks. A mistaken role is editable. Changes create revisions.

## Minute two - define and validate the forecast
In AutoML select Classification, outcome, group entity_id and no time key. Choose elapsed, severity, channel and remarks. Exclude historical_action because the decision precedes the intervention. Approve training. In Models review the trial history, validation macro F1, baseline and holdout. Activate the candidate explicitly. Click Explain for sampled SHAP or holdout diagnostics. The first SHAP calculation can take time while the numerical libraries initialize.

## Minute three - approve policy
In Actions choose Delayed as the forecast. Add Send quote and Schedule demo as separate drafts. Write a next step for each. The lower operator order wins. If costs and benefits are unknown leave them blank. Choose historical_action and outcome and enter On time as the desired value. Authorize the list. Generate decisions. Inspect similar cases, eligibility and alternatives. Options are illustrative operator choices. A historical association does not demonstrate effectiveness.

## Minute four - review evidence
In Review select a row, check the source and record a decision. Leave the eventual outcome blank until it is observed. In Simulator change severity and compare the score and recommendation. Open Agents to run an investigation and expand individual tool outputs. Ask Copilot about missing columns or a generated record ID.

## Minute five - audit
Use Knowledge to search for integration request. Evaluation runs the deterministic retrieval comparisons. Inspect monitoring and download the private ZIP from Reports. Refresh the browser and switch revisions in the header. Restoring a previous revision copies that snapshot into a new revision.

## Additional examples
The same grouped recipe works with demo_banking, demo_commerce, demo_healthcare, demo_it_service and demo_maintenance. Choose action names actually present in those files. The generator uses issue-specific action frequencies, elapsed time, severity and noise. It does not encode a causal benefit from those actions. Inspect demo.py to reproduce the examples.
For a no-target workflow import F_no_target.csv and generate suggestions without training. Use D_history.csv for next event with entity_id, observed and event. For A_classification.csv choose signal and zone and try G_unseen.csv for batch scoring. Import randomized.csv for a separate controlled-treatment demonstration.


---

## Source: VERIFY

# Verification guide

The test suite includes loader safety, CSV encoding, Excel worksheet selection and legacy XLS, discovery, seven cleaning strategies, frequency features, TF-IDF negation, classification, regression, sequential validation and cutoff purging, batch compatibility, fallback generation, schema validation, review capture, pipeline round-trip and export. Streamlit AppTest drives both the classification workflow and next-event workflow.

Run from this directory with Python 3.11 and the dependencies in requirements.txt.

1. Run python -m pytest -q.
2. Run streamlit run app.py.
3. In a second terminal run Invoke-RestMethod http://localhost:8501/_stcore/health and expect ok.
4. Follow the first-decision walkthrough in ../README.md. Download the ZIP, open manifest.json and inspect the errors list.

The delivery environment used Linux and Python 3.11. Docker, Windows, optional UI extensions and live Gemini were outside the verified run. API tests exercise a simulated provider, malformed output, consent and keyless operation. Synthetic data validates software behavior only. Validate real-world performance independently.
