#Requires -Version 5.1
<#
.SYNOPSIS
    Start DocuMind's quota-aware worker supervisor when you sign in to Windows.

.DESCRIPTION
    Creates a shortcut in the per-user Startup folder (no administrator rights
    needed) that runs backend/scripts/worker_supervisor.py with pythonw.exe at
    every logon, then starts the supervisor right away.

    The supervisor starts the Celery worker + beat, stops the worker when the
    daily AI quota is spent, and resumes it after midnight (Asia/Bangkok).

.PARAMETER Remove
    Remove the startup shortcut and stop the running supervisor.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File backend\scripts\install_autostart.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File backend\scripts\install_autostart.ps1 -Remove
#>
param([switch]$Remove)

$ErrorActionPreference = "Stop"

$backend = Split-Path -Parent $PSScriptRoot
$pythonw = Join-Path $backend ".venv\Scripts\pythonw.exe"
$supervisor = Join-Path $backend "scripts\worker_supervisor.py"
$startup = [Environment]::GetFolderPath("Startup")
$shortcutPath = Join-Path $startup "DocuMind AI Worker.lnk"

function Get-SupervisorProcesses {
    Get-CimInstance Win32_Process |
        Where-Object { $_.CommandLine -like "*worker_supervisor.py*" }
}

function Get-CeleryProcesses {
    Get-CimInstance Win32_Process |
        Where-Object { $_.CommandLine -like "*app.workers.celery_app.celery_app*" }
}

if (-not (Test-Path $pythonw)) {
    throw "pythonw.exe not found at $pythonw - create the venv first (python -m venv .venv)"
}
if (-not (Test-Path $supervisor)) {
    throw "Not found: $supervisor"
}

if ($Remove) {
    if (Test-Path $shortcutPath) {
        Remove-Item $shortcutPath -Force
        Write-Host "Removed startup shortcut: $shortcutPath" -ForegroundColor Yellow
    } else {
        Write-Host "No startup shortcut to remove." -ForegroundColor Yellow
    }

    Get-SupervisorProcesses | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Get-CeleryProcesses | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Write-Host "Supervisor stopped (worker and beat are stopped too)." -ForegroundColor Yellow
    exit 0
}

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = "`"$supervisor`""
$shortcut.WorkingDirectory = $backend
$shortcut.WindowStyle = 7
$shortcut.Description = "DocuMind Celery worker and beat, paused automatically when the AI quota is spent"
$shortcut.Save()

if (Get-SupervisorProcesses) {
    Write-Host "Supervisor is already running - not starting a second copy." -ForegroundColor Yellow
} else {
    $stale = Get-CeleryProcesses
    if ($stale) {
        $stale | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Write-Host "Stopped stale worker/beat from a previous run." -ForegroundColor Yellow
    }
    Start-Process -FilePath $pythonw -ArgumentList "`"$supervisor`"" -WorkingDirectory $backend -WindowStyle Hidden
    Start-Sleep -Seconds 3
}

Write-Host ""
Write-Host "Installed." -ForegroundColor Green
Write-Host "  shortcut : $shortcutPath (runs at every logon)"
Write-Host "  script   : $supervisor"
Write-Host "  logs     : $backend\logs\supervisor.log, worker.log, beat.log"
Write-Host ""
Write-Host "Remove with: powershell -ExecutionPolicy Bypass -File `"$PSScriptRoot\install_autostart.ps1`" -Remove"
