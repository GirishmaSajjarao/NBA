foreach ($port in 8520,8020) {
    $file="$PSScriptRoot\storage\$port.pid"
    if (Test-Path $file) {
        $number,$ticks=(Get-Content $file) -split ' '
        $proc=Get-Process -Id $number -ErrorAction SilentlyContinue
        if ($proc -and $proc.StartTime.Ticks -eq [long]$ticks -and $proc.ProcessName -eq "python") {
            Stop-Process -InputObject $proc
        }
    }
}
