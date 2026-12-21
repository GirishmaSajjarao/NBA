# 3.1 architecture and boundaries
The application uses a single React origin and authenticated FastAPI routers. A signed revision holds dataset, document index, fitted pipeline, run traces, decisions, human feedback and guided stage outputs. Account identity comes from session state. A server-supplied account ID determines the vault path. User-supplied revision numbers cannot select another account.

## Guided execution
The start endpoint creates a new synthetic claims workspace. Each operation validates the next expected stage and requires explicit approval at training, activation, policy generation and human review. The server records the result as a new revision. The guided path uses real discovery, exploratory cleaning, NLP, training, indexing and QA services. The read-only planner runs separately in Agents. It cannot modify model or policy state.

## Decision dossier
A user selects an existing record. The backend joins the record, matching workflow reviews, input fields, model version, retrieved document chunks and training examples. Current document matches are displayed separately from the historical authorized ranking. They are not proof that a policy was active at scoring time. The normal dossier computes SHAP on demand. The guided example stores SHAP with its workflow ID. Without a model or sufficient policy support, unavailable values are labeled explicitly.

## Local deployment
The 3.0 legacy Streamlit service remains a separate, unauthenticated loopback application. The multitenant controls cover the React API only. SQLite, process-local limits and cooperative timeouts are suitable for a controlled demonstration. For wider deployment isolate model workers, protect the storage directory, enforce transport security and replace single-host session controls.
