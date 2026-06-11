$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Virtual environment was not found. Installing dependencies..." -ForegroundColor Yellow
    & "$projectRoot\install.ps1"
}

$port = 8601
$client = New-Object System.Net.Sockets.TcpClient
$connectTask = $client.ConnectAsync("127.0.0.1", $port)
$isRunning = $connectTask.Wait(300)
$client.Close()

if ($isRunning) {
    Write-Host "PM workspace is already running: http://localhost:$port" -ForegroundColor Cyan
} else {
    Write-Host "Starting PM workspace..." -ForegroundColor Green
    Write-Host "Open: http://localhost:$port" -ForegroundColor Cyan
    & ".\.venv\Scripts\python.exe" -m uvicorn impact_app:app --host 127.0.0.1 --port $port
}
