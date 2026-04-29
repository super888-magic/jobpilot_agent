# Run on the Windows Server after the project has been copied to C:\jobpilot-agent.
$ErrorActionPreference = "Stop"

$ProjectRoot = "C:\jobpilot-agent"
$BackendRoot = Join-Path $ProjectRoot "backend"
$TaskName = "JobPilotBackend"

if (-not (Test-Path $BackendRoot)) {
    throw "Backend root not found: $BackendRoot"
}

$PythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonCommand) {
    throw "Python executable not found in current PowerShell. Install Python or add it to PATH before registering the task."
}
$PythonExe = $PythonCommand.Source
[Environment]::SetEnvironmentVariable("JOBPILOT_PYTHON_EXE", $PythonExe, "Machine")
Write-Host "Using Python executable for backend task: $PythonExe"

$action = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument "-m uvicorn app.main:app --host 0.0.0.0 --port 8000" `
    -WorkingDirectory $BackendRoot
$trigger = New-ScheduledTaskTrigger -AtStartup
$principal = New-ScheduledTaskPrincipal -UserId "Administrator" -LogonType Interactive -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host "Scheduled task '$TaskName' installed and started."
