# NEXTGEN AI 3.1
From Data to Intelligent Decisions

[Open the live demo](https://nextgen-ai-nba.onrender.com) and select Create account, then Start Demo. Use only synthetic data. Free hosting can take time to wake and can lose data on redeploy.

See [deployment and verification](DEPLOYMENT_STATUS.md) for the hosted profile. Use synthetic data only on public demonstrations.

A local decision intelligence workbench. Use historical tables to investigate quality, validate a forecast, assess approved responses, and keep a separate review record. The application separates historical evidence from causal claims. It runs without a hosted AI key.

## Windows 11 quick start
Extract the archive into a writable folder. Open PowerShell there. Install uv or the Python 3.11 launcher. Initial setup needs package access. The compiled React client is included.

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start.ps1

Open http://127.0.0.1:8020 and choose Create account. Use a new account name and a unique password of 12 or more characters. Select Start Demo for the guided healthcare walkthrough, or import a table in Datasets. See FIVE_MINUTE_DEMO.md and PROVIDER.md. Each account starts empty. Accounts own independent vaults. Old local checkpoints stay in the separate 2.0 fallback at http://127.0.0.1:8520. Do not expose that fallback to other users.

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\test.ps1
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\stop.ps1

See USER_GUIDE.md for the demonstration, SECURITY.md for the trust boundary and DEPLOYMENT_GUIDE.md for optional models, admin setup and Docker. Read FEATURE_MATRIX.md and TEST_REPORT.md for coverage. The handbook includes screenshots, diagrams and interview material.
