# Run this script in Alibaba Cloud Workbench as Administrator.
$ErrorActionPreference = "Stop"

function Assert-Administrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw "Please run PowerShell as Administrator."
    }
}

Assert-Administrator

Write-Host "Installing OpenSSH Server capability if needed..."
$capability = Get-WindowsCapability -Online | Where-Object Name -like 'OpenSSH.Server*'
if ($capability.State -ne "Installed") {
    Add-WindowsCapability -Online -Name $capability.Name
}

Write-Host "Starting sshd and setting automatic startup..."
Start-Service sshd
Set-Service -Name sshd -StartupType Automatic

Write-Host "Creating Windows Firewall rule for TCP 22 if needed..."
if (-not (Get-NetFirewallRule -Name "OpenSSH-Server-In-TCP" -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule `
        -Name "OpenSSH-Server-In-TCP" `
        -DisplayName "OpenSSH Server (sshd)" `
        -Enabled True `
        -Direction Inbound `
        -Protocol TCP `
        -Action Allow `
        -LocalPort 22 | Out-Null
}

Write-Host ""
Write-Host "OpenSSH status:"
Get-Service sshd | Select-Object Name, Status, StartType
Write-Host ""
Write-Host "Next step: open Alibaba Cloud Security Group inbound TCP 22 for your current public IP, then test from local:"
Write-Host "ssh Administrator@120.26.106.139"

