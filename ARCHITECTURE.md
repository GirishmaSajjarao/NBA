# Application architecture
React uses same-origin FastAPI requests. Account authentication precedes every project route. A request-scoped principal selects an account directory. The active identity is captured when launching background work. Workspace name and revision select a signed snapshot inside that directory.

## Components
web/main.tsx renders the overview. web/Studio.tsx owns navigation, account screens, training job polling, decisions, reviews and diagnostics. api.py registers authentication and the protected API before serving web/dist. src/routes.py validates application operations. src/workflow.py routes tool tasks. Scikit-learn and Optuna run on CPU. The report exporter assembles an in-memory private ZIP.

## Data model
SQLite contains revision metadata, a compressed signed state and a timestamp. A revision carries raw and exploratory frames, schema, fitted pipelines, pending rows, policy settings, decisions, review history, retrieval index and workflow events. Editing creates a new revision. Selecting an earlier snapshot and writing from it creates a branch. The latest revision opens by default. Each active dashboard view sends the chosen version explicitly.

## Operational trade-offs
A single background worker limits concurrent fits. Job status and cancellation signals are process-local. Checkpoints survive restarts, running tasks do not. Concurrent saves can create sibling revisions. No automatic merge exists. Storing full snapshots favors reliable rollback over low disk consumption. The Streamlit interface is preserved separately for trusted local legacy projects.
