$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:MPLCONFIGDIR="$PSScriptRoot\storage\mpl"
$python="$PSScriptRoot\.nextgen\Scripts\python.exe"
if (!(Test-Path $python)) {
    $python="$PSScriptRoot\.runtime\cpython-3.11.17-windows-x86_64-none\python.exe"
    if (!(Test-Path $python)) { throw "Run .\setup.ps1 first" }
    $env:PYTHONPATH="$PSScriptRoot\.extra;$PSScriptRoot\.venv\Lib\site-packages"
}
