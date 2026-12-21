# Version 3.2.1
The [stored dataset guide](INGESTION.md) supersedes the direct upload limits below for the React file picker. The following record is historical.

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
