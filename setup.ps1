$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
if (!(Test-Path web\dist\index.html)) { throw "Missing React build. Run npm ci and npx vite build inside web." }
if (Get-Command uv -ErrorAction SilentlyContinue) {
    if (!(Test-Path .nextgen\Scripts\python.exe)) {
        uv venv --python 3.11 .nextgen
        if ($LASTEXITCODE) { throw "Python environment creation failed" }
    }
    uv pip install --python .nextgen\Scripts\python.exe -r requirements.txt
} else {
    py -3.11 -m venv .nextgen
    if ($LASTEXITCODE) { throw "Install uv or Python 3.11, then retry" }
    .nextgen\Scripts\python.exe -m pip install -r requirements.txt
}
if ($LASTEXITCODE) { throw "Dependency setup failed" }
.nextgen\Scripts\python.exe -c "import streamlit, api, optuna, shap, src.automl, src.printing, ui.studio; print('Backend and Streamlit imports ready')"
if ($LASTEXITCODE) { throw "Readiness check failed" }
