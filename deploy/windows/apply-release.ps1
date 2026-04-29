# Run this script in Alibaba Cloud Workbench as Administrator after uploading jobpilot-agent.zip.
param(
    [string]$ZipPath = "C:\Users\Administrator\Downloads\jobpilot-agent.zip",
    [string]$ProjectRoot = "C:\jobpilot-agent"
)

$ErrorActionPreference = "Stop"

function Stop-JobPilot {
    Stop-ScheduledTask -TaskName JobPilotBackend -ErrorAction SilentlyContinue
    Stop-ScheduledTask -TaskName JobPilotCaddy -ErrorAction SilentlyContinue

    Get-CimInstance Win32_Process |
        Where-Object { $_.CommandLine -match 'uvicorn|app.main:app|jobpilot-agent\\backend|caddy' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

if (-not (Test-Path $ZipPath)) {
    throw "Release zip not found: $ZipPath"
}

$Parent = Split-Path -Parent $ProjectRoot
$BackupRoot = Join-Path $Parent ("jobpilot-agent-backup-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
$TempRoot = Join-Path $Parent "jobpilot-agent-new"

Write-Host "Stopping running tasks..."
Stop-JobPilot

if (Test-Path $TempRoot) {
    Remove-Item -LiteralPath $TempRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $TempRoot -Force | Out-Null

Write-Host "Expanding release zip..."
Expand-Archive -LiteralPath $ZipPath -DestinationPath $TempRoot -Force

if (Test-Path $ProjectRoot) {
    Write-Host "Backing up current project to $BackupRoot"
    Move-Item -LiteralPath $ProjectRoot -Destination $BackupRoot
}

Write-Host "Installing new project..."
Move-Item -LiteralPath $TempRoot -Destination $ProjectRoot

if (Test-Path $BackupRoot) {
    $EnvFile = Join-Path $BackupRoot ".env"
    $DbFile = Join-Path $BackupRoot "backend\jobpilot.db"
    $UploadsDir = Join-Path $BackupRoot "uploads"

    if (Test-Path $EnvFile) {
        Copy-Item -LiteralPath $EnvFile -Destination (Join-Path $ProjectRoot ".env") -Force
    }
    if (Test-Path $DbFile) {
        Copy-Item -LiteralPath $DbFile -Destination (Join-Path $ProjectRoot "backend\jobpilot.db") -Force
    }
    if (Test-Path $UploadsDir) {
        Copy-Item -LiteralPath $UploadsDir -Destination (Join-Path $ProjectRoot "uploads") -Recurse -Force
    }
}

$EnvPath = Join-Path $ProjectRoot ".env"
if (-not (Test-Path $EnvPath)) {
    Copy-Item -LiteralPath (Join-Path $ProjectRoot "deploy\windows\server-env-template.txt") -Destination $EnvPath
    Write-Host "Created .env from template. Edit $EnvPath and fill real secrets before starting tasks."
}

Write-Host "Installing backend dependencies..."
Set-Location (Join-Path $ProjectRoot "backend")
python -m pip install -r requirements.txt

Write-Host "Reinstalling backend scheduled task..."
Set-Location $ProjectRoot
powershell.exe -ExecutionPolicy Bypass -File (Join-Path $ProjectRoot "deploy\windows\install-backend-task.ps1")

Write-Host "Restarting Caddy task if present..."
if (Get-ScheduledTask -TaskName JobPilotCaddy -ErrorAction SilentlyContinue) {
    Start-ScheduledTask -TaskName JobPilotCaddy
}

Start-Sleep -Seconds 5
Write-Host "Health checks:"
Invoke-WebRequest http://127.0.0.1:8000/health -UseBasicParsing | Select-Object -ExpandProperty Content
Invoke-WebRequest http://127.0.0.1/api/health -UseBasicParsing | Select-Object -ExpandProperty Content
