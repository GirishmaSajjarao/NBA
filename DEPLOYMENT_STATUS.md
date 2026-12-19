# Deployment and verification
The hosted demo uses the NBA main branch, a Docker image, one Uvicorn worker on port 10000 and /healthz. This check opens the account database and verifies that the frontend exists. Only the platform's external hostname and loopback hosts are trusted. Use HTTPS. Streamlit stays local.

Free hosting is a disposable demonstration. Accounts, sessions, datasets, models and history use the instance filesystem and can disappear after replacement or restart. Never upload real healthcare or personal records. Keep the synthetic sample small. The upload limit is 5 MiB and the table limit is 5000 rows. SHAP, optimization and concurrent training may exceed available memory. Optional downloaded encoders and hosted provider secrets are absent by default. Administrative test execution requires an administrator.

Local Compose uses its own named volume for persistence. Run docker compose up --build and verify http://127.0.0.1:8020/healthz. For production use durable private storage, operational monitoring and access restrictions before accepting any real data.
