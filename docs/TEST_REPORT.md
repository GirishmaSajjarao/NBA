# Test and validation report

## Current release result

The full command `pytest tests -q -p no:cacheprovider --basetemp=storage/v40-full-20261221 --junitxml=storage/v40-full-20261221.xml` completed with **84 passed, 0 failed and 0 errors** in 217.42 seconds. Three SHAP `PendingDeprecationWarning` messages came from the installed dependency and did not change the result.

The 4.0 foundation increment adds evidence-backed task discovery and verified exports for the original table, current cleaned table and task assessment. The focused task-discovery/export checks pass 3/3.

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

## Hosted validation

The public API journey passed registration, login, account isolation, synthetic upload, cleaning, NLP, every guided stage, agent planning, the NBA dossier, human review, QA, PDF, XLSX, JSON, CSV and ZIP reports, batch prediction, monitoring and logout. Browser validation passed registration messages, email login, username login, desktop and mobile layout and the 50,000-row paginated table preview. The Render readiness endpoint returned HTTP 200.

## Historical context

The 3.1 release recorded 57 passing tests and the earlier 3.0 run recorded 50 passing tests. Those results remain historical context only. The current 84-test result is the release gate for the cleaned tree. Retrieval measurements, scale measurements and optional dependency checks are documented separately in `EVALUATION.md` and `PERFORMANCE.md`.

## Boundaries

No live Gemini key was used. The provider protocol, local fallback, timeout handling and validation paths are tested without exposing credentials. Docker Compose syntax and configuration are retained, but the current release gate uses the native Windows environment and the deployed Render service. No real healthcare or personal data was used.
