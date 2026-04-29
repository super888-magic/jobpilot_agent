param(
    [switch]$SkipFrontendBuild
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$ReleaseDir = Join-Path $Root "release"
$StageDir = Join-Path $ReleaseDir "jobpilot-agent"
$ZipPath = Join-Path $ReleaseDir "jobpilot-agent.zip"
$FrontendRoot = Join-Path $Root "frontend"

if (-not $SkipFrontendBuild) {
    Write-Host "Building frontend..."
    Push-Location $FrontendRoot
    try {
        npm run build
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }
    }
    finally {
        Pop-Location
    }
}
else {
    $DistDir = Join-Path $FrontendRoot "dist"
    if (-not (Test-Path (Join-Path $DistDir "index.html"))) {
        throw "frontend\dist is missing. Run npm run build before using -SkipFrontendBuild."
    }
    Write-Host "Skipping frontend build; packaging existing frontend\dist."
}

if (Test-Path $StageDir) {
    Remove-Item -LiteralPath $StageDir -Recurse -Force
}
New-Item -ItemType Directory -Path $StageDir -Force | Out-Null

robocopy $Root $StageDir /E `
    /XD ".git" ".codex" "node_modules" ".npm-cache" ".venv" "__pycache__" "uploads" ".pytest_cache" "pytest-cache-files" ".browser-profile-aliyun" "release" `
    /XF ".env" "*.db" "*.log" "*.pyc" | Out-Host
if ($LASTEXITCODE -ge 8) {
    exit $LASTEXITCODE
}

if (Test-Path $ZipPath) {
    Remove-Item -LiteralPath $ZipPath -Force
}
Compress-Archive -Path (Join-Path $StageDir "*") -DestinationPath $ZipPath -Force
Write-Host "Release package created: $ZipPath"
