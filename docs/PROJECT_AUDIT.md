# Project audit and source inventory

Audit date: 21 December 2026. This report describes the current source tree and verified behavior. Historical 2.0 and 3.0 checkpoints are not treated as production dependencies.

## Current architecture inventory

The production entry points are `api.py` for FastAPI and `app.py` for the preserved local Streamlit interface. React source is under `web/`, compiled assets are under `web/dist/`, domain logic is under `src/`, Streamlit views are under `ui/`, tests are under `tests/`, synthetic fixtures are under `samples/`, and retrieval and agent evidence is under `evaluation/` and `evidence/`.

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
