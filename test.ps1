. "$PSScriptRoot\runtime.ps1"
& $python -m pytest tests -q
exit $LASTEXITCODE
