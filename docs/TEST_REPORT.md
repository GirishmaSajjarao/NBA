# Test and validation report

## Current release result

The clean full command `pytest tests -q -p no:cacheprovider --basetemp=storage/v40-full-clean --junitxml=storage/v40-full-clean.xml` completed with **84 passed, 0 failed and 0 errors** in 10,786.30 seconds. Three SHAP `PendingDeprecationWarning` messages came from the installed dependency and did not change the result.

The 4.0 connected-workflow increment adds trainable task configurations, real anomaly/segmentation fitting, persisted stage artifacts and model-summary exports. The focused task-discovery/export checks pass 3/3, and the isolated browser journey passes.

The focused NLP and cleaning checks passed 10 tests. The Vite production client build completed successfully with only the known module-level directive warning from `lucide-react`.

## Coverage

| Area | Result |
|---|---|
| Loader, schema, formats and cleaning | Passed |
| NLP negation, sentiment and text statistics | Passed |
| RAG retrieval and source citations | Passed |
| AutoML, leakage guards, Optuna and explanations | Passed |
| Agent routing, validation and structured traces | Passed |
| Authentication, sessions and workspace isolation | Passed |
| API routes and restart persistence | Passed |
| Guided demo, reports and exports | Passed |
| Universal task discovery and stage exports | Passed |
| Train-from-discovery and unsupervised task models | Passed |
| Persisted artifacts and model-summary download | Passed |

## Hosted validation

The public API journey passed registration, login, account isolation, synthetic upload, cleaning, NLP, every guided stage, agent planning, the NBA dossier, human review, QA, PDF, XLSX, JSON, CSV and ZIP reports, batch prediction, monitoring and logout. Browser validation passed registration messages, email login, username login, desktop and mobile layout and the 50,000-row paginated table preview. The Render readiness endpoint returned HTTP 200.

After commit `5ae4d0f`, the live service was smoke-tested again on the existing Render URL: synthetic registration (HTTP 200), login (200), `demo_sales.csv` import (200), project/task discovery (200; 11 tasks, 10 trainable), task JSON export (200), NLP run with persisted `nlp` artifact (200), artifact download (200), and logout (200). The served production bundle contained the 4.0 Task Discovery UI and NEXTGEN AI 4.0 branding. The smoke account and workspace used synthetic data only.

## Historical context

The 3.1 release recorded 57 passing tests and the earlier 3.0 run recorded 50 passing tests. Those results remain historical context only. The current 84-test result is the release gate for the cleaned tree. Retrieval measurements, scale measurements and optional dependency checks are consolidated in `PROJECT_GUIDE.md`.

## Boundaries

No live Gemini key was used. The provider protocol, local fallback, timeout handling and validation paths are tested without exposing credentials. Docker Compose syntax and configuration are retained, but the current release gate uses the native Windows environment and the deployed Render service. No real healthcare or personal data was used.
