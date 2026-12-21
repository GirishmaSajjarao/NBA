# NEXTGEN AI 3.2 test execution report

Run date: 2026-12-21
Command: `pytest tests -q -p no:cacheprovider --basetemp=storage/final-20261221 --junitxml=storage/final.xml`
Result: **81 passed, 0 failed, 0 errors** in 261.77 seconds. Three SHAP `PendingDeprecationWarning` messages were emitted by the installed dependency and do not change the result.

## Coverage represented by the suite

| Area | Result |
|---|---|
| Loader, schema and cleaning | Passed |
| NLP negation, sentiment and text handling | Passed, including the new deterministic sentiment and text-insight checks. |
| RAG retrieval and source citations | Passed |
| AutoML, leakage guards and explainability | Passed |
| Agent routing, validation and structured traces | Passed |
| Authentication, sessions and workspace isolation | Passed |
| API routes and persistence | Passed |
| Guided demo and report generation | Passed |

## Hosted and scale evidence

The verified synthetic hosted checks recorded in `PERFORMANCE_32.md` include 170,189-row and 250,000-row ingestion and scoring runs, with upload, scan, batch latency and process RSS captured. The live browser checks cover desktop and mobile 50,000-row upload, paginated preview, registration, email login and username login. `/healthz` returned `{"status":"ok"}` on the existing Render service.

## Reproduction

On Windows, run `setup.ps1` once and then `run.bat`. For a test-only run use `test.ps1`. The compiled client is already in `web/dist`. Provider-specific tests remain local-only and use the deterministic fallback when no provider credentials are configured.
