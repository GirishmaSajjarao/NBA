# NEXTGEN AI 3.2.1 + 4.0 foundation
From Data to Intelligent Decisions

For large uploads use Datasets. Read [the 3.2 ingestion guide](docs/INGESTION.md) for resumable imports, full-table scoring, sampling and local worker limits.

The verified 4.0 foundation adds a Task discovery workspace. After any import, it explains which forecasting, anomaly, segmentation, text or next-step workflows are suitable from the observed schema and data evidence, including blockers and a downloadable assessment. It does not invent labels, predictions or business metrics.

[Open the live demo](https://nextgen-ai-nba.onrender.com) and select Create account, then Start Demo. Use only synthetic data. Free hosting can take time to wake and can lose data on redeploy.

See [deployment and verification](docs/DEPLOYMENT_STATUS.md) for the hosted profile. Use synthetic data only on public demonstrations.

A local decision intelligence workbench. Use historical tables to investigate quality, validate a forecast, assess approved responses, and keep a separate review record. The application separates historical evidence from causal claims. It runs without a hosted AI key.

## Windows 11 quick start
Extract the archive into a writable folder. Open PowerShell there. Install uv or the Python 3.11 launcher. Initial setup needs package access. The compiled React client is included.

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start.ps1

For a one-command launch after setup, double-click `run.bat`.

Open http://127.0.0.1:8020 and choose Create account. Use a new account name and a unique password of 12 or more characters. Select Start Demo for the guided healthcare walkthrough, or import a table in Datasets. See [the five-minute demo](docs/FIVE_MINUTE_DEMO.md) and [provider configuration](docs/PROVIDER.md). Each account starts empty. Accounts own independent vaults. Old local checkpoints stay in the separate 2.0 fallback at http://127.0.0.1:8520. Do not expose that fallback to other users.

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\test.ps1
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\stop.ps1

See [the user guide](docs/USER_GUIDE.md) for the demonstration, [security](docs/SECURITY.md) for the trust boundary and [deployment guide](docs/DEPLOYMENT_GUIDE.md) for optional models, admin setup and Docker. Read the [feature matrix](docs/FEATURE_MATRIX.md), [project audit](docs/PROJECT_AUDIT.md) and [test report](docs/TEST_REPORT.md) for coverage. The final [project handbook](docs/NEXTGEN_Handbook.pdf) includes architecture, diagrams and interview material.

## Account access in 3.1.1
Register with a full name, username, email and matching password of 12 to 128 characters. Sign in with either identifier. Username and email lookups ignore capitalization and surrounding spaces. Passwords are exact. Existing two-field API clients may still submit name and password. A two-field email registration receives a generated username. Legacy username accounts without an email keep their existing login.

The first database open applies an additive SQLite migration. Back up storage before upgrades. The free Render service has no persistent disk. A replacement instance cannot migrate data that is no longer present.

Optional email verification requires SMTP_HOST, SMTP_FROM and a STARTTLS server. SMTP_PORT defaults to 587. Supply SMTP_USER and SMTP_PASSWORD through server environment settings if required. Use Verify email after signing in. Codes expire after ten minutes or five unsuccessful attempts. Verification is optional and unverified addresses are not proof of ownership. The free host may restrict outgoing SMTP.

Run python auth_browser.py to test registration locally with Edge. An optional URL runs the test against that deployment and creates a synthetic account.
