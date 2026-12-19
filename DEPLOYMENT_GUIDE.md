# Hosted demo
See DEPLOYMENT_STATUS.md for the public URL, live verification and free hosting constraints.

# Windows and Docker
Run setup.ps1 in the project root. The preferred runtime is Python 3.11 installed via uv. An alternative uses py -3.11. The .nextgen environment is local to this directory. Run start.ps1 and visit http://127.0.0.1:8020. The legacy Streamlit service listens on 8520. Run stop.ps1 before relocating the project. Logs are stored under storage.

## Optional features
The prebuilt frontend runs without Node. To rebuild install Node, open web, run npm ci followed by npx vite build, then return to the project root. The optional CPU semantic path can be installed in PowerShell as follows.

    uv pip install --python .nextgen\Scripts\python.exe sentence-transformers --torch-backend cpu
    .\.nextgen\Scripts\python.exe download_model.py

The download populates storage/minilm. The archive excludes weights. Build the MiniLM index under Knowledge. TF-IDF and BM25 work without the download. Other optional packages are listed in requirements-ai.txt. For English entities install spaCy then run python -m spacy download en_core_web_sm using the project interpreter. Install requirements-browser.txt for the Edge test. Browser tests use a temporary server and disposable accounts.

## Administration
Create a normal account first. The local operator may promote an existing account using the command below, replacing ACCOUNT with its name. The account must sign in again. To revoke admin access use user instead of admin.

    .\.nextgen\Scripts\python.exe -m src.access ACCOUNT admin

By default, copy the complete storage/accounts3 directory for backup. The legacy location is storage/v2. Setting NEXTGEN_HOME puts accounts3 under that chosen root. Keep these paths private. Never load someone else's database and signing keys.

## Containers
Use Docker Desktop Linux containers and docker compose up --build. Both services use a named volume and loopback ports. Run docker compose down without removing volumes. Do not run native and container services on the same ports. Docker launch was not verified. For network deployments separate the unauthenticated legacy service, enforce TLS, trusted hosts and proxy limits, and review backups, privacy, tenant controls and worker isolation first.

## Reproducing the optional 3.1 checks
Use the same project Python environment for optional dependencies. Install XGBoost, LightGBM, CatBoost and spaCy 3.8 with its matching en_core_web_sm model. The recorded versions and three-fold metrics are in evidence/optional.json. Run verify_optional.py for the classification and entity tests. Use requirements-browser.txt and Edge for interview_test.py. To regenerate the release run release.py after creating the evidence and screenshots.

The Compose project supports APP_PORT and STUDIO_PORT overrides. The local Docker attempt on ports 18031 and 18531 failed while unpacking an image. The native services remain the verified deployment.
