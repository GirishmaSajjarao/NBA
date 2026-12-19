. "$PSScriptRoot\runtime.ps1"
$env:NEXTGEN_STUDIO_PORT="8520"
New-Item -ItemType Directory -Force storage | Out-Null
foreach ($port in 8520,8020) {
    if (Test-NetConnection 127.0.0.1 -Port $port -InformationLevel Quiet -WarningAction SilentlyContinue) {throw "Port $port is already occupied"}
}
foreach ($port in 8520,8020) {
    $params=if ($port -eq 8520) {"-m streamlit run app.py --server.address=127.0.0.1 --server.port=8520 --server.fileWatcherType=none"} else {"-m uvicorn api:app --host 127.0.0.1 --port 8020"}
    $proc=Start-Process -FilePath $python -ArgumentList $params -PassThru -WindowStyle Hidden -RedirectStandardError "storage\$port.log" -RedirectStandardOutput "storage\$port.out"
    "$($proc.Id) $($proc.StartTime.Ticks)" | Set-Content "storage\$port.pid"
}
foreach ($url in "http://127.0.0.1:8520/_stcore/health","http://127.0.0.1:8020/") {
    for ($n=0;$n -lt 90;$n++) {
        try { Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 2 | Out-Null; break } catch { Start-Sleep 1 }
    }
    if ($n -eq 90) {throw "Readiness timeout for $url. See storage logs."}
}
Write-Output "Studio http://127.0.0.1:8520   Dashboard http://127.0.0.1:8020   API http://127.0.0.1:8020/docs"
