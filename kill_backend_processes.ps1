# Kill all backend server processes on port 8000

Write-Host "Finding processes on port 8000..." -ForegroundColor Yellow

# Get PIDs listening on port 8000
$pids = netstat -ano | Select-String ":8000.*LISTENING" | ForEach-Object {
    ($_ -split '\s+')[-1]
} | Sort-Object -Unique

if ($pids) {
    Write-Host "Found processes: $($pids -join ', ')" -ForegroundColor Cyan

    foreach ($pid in $pids) {
        try {
            Stop-Process -Id $pid -Force -ErrorAction Stop
            Write-Host "✓ Killed process $pid" -ForegroundColor Green
        }
        catch {
            Write-Host "✗ Could not kill process $pid: $_" -ForegroundColor Red
        }
    }

    Start-Sleep -Seconds 2

    # Check if port is now free
    $remaining = netstat -ano | Select-String ":8000.*LISTENING"
    if ($remaining) {
        Write-Host "`nWarning: Some processes still listening on port 8000" -ForegroundColor Yellow
        Write-Host $remaining
    }
    else {
        Write-Host "`n✓ Port 8000 is now free!" -ForegroundColor Green
    }
}
else {
    Write-Host "✓ Port 8000 is already free!" -ForegroundColor Green
}
