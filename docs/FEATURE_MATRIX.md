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
