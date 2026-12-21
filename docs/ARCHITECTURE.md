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
