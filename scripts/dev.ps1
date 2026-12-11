#Requires -Version 5.1
<#
.SYNOPSIS
    Start, stop or inspect the DocuMind development stack.

.DESCRIPTION
    start    - ensure Docker is up, start infrastructure, apply migrations,
               then start the API (port 8000), the Vite dev server (5173) and
               the worker/beat supervisor.
    stop     - stop only the API and the frontend dev server.
    stop-all - stop the API, frontend, worker/beat supervisor and containers.
    status   - show what is running and the remaining AI quota.

    Nothing starts by itself at logon by default (keeps slow machines light).
    "start" also launches scripts\worker_supervisor.py, so queued documents are
    processed without installing the optional Windows autostart shortcut.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 start
    powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 stop
    powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 stop-all
    powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 status
#>
param(
    [ValidateSet("start", "stop", "stop-all", "status")]
    [string]$Action = "start"
)

$ErrorActionPreference = "Continue"

$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$python = Join-Path $backend ".venv\Scripts\python.exe"
$logs = Join-Path $backend "logs"
$dockerDesktop = Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop\Docker Desktop.exe"

function Test-Port([int]$Port) {
    return [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

function Stop-Port([int]$Port) {
    $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    foreach ($connection in $connections) {
        Stop-Process -Id $connection.OwningProcess -Force -ErrorAction SilentlyContinue
    }
}

function Wait-Port([int]$Port, [int]$Seconds) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    while (-not (Test-Port $Port) -and (Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 2
    }
    return (Test-Port $Port)
}

function Wait-Http([string]$Url, [int]$Seconds) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) { return $true }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    return $false
}

function Ensure-Docker {
    & docker info *> $null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[ok] Docker is running" -ForegroundColor Green
        return
    }

    if (Test-Path $dockerDesktop) {
        Write-Host "[..] starting Docker Desktop (this can take a minute)" -ForegroundColor Yellow
        Start-Process -FilePath $dockerDesktop | Out-Null
    } else {
        Write-Host "[!!] Docker Desktop not found - start it manually" -ForegroundColor Red
    }

    $deadline = (Get-Date).AddMinutes(3)
    do {
        Start-Sleep -Seconds 5
        & docker info *> $null
    } while ($LASTEXITCODE -ne 0 -and (Get-Date) -lt $deadline)

    if ($LASTEXITCODE -ne 0) {
        throw "Docker did not become ready in 3 minutes. Open Docker Desktop and try again."
    }
    Write-Host "[ok] Docker is ready" -ForegroundColor Green
}

function Get-Supervisor {
    Get-CimInstance Win32_Process |
        Where-Object { $_.CommandLine -like "*worker_supervisor.py*" }
}

function Get-CeleryProcesses {
    Get-CimInstance Win32_Process |
        Where-Object { $_.CommandLine -like "*app.workers.celery_app.celery_app*" }
}

function Start-Supervisor {
    if (Get-Supervisor) {
        Write-Host "[ok] worker/beat supervisor already running" -ForegroundColor Green
        return
    }
    $pythonw = Join-Path $backend ".venv\Scripts\pythonw.exe"
    $supervisor = Join-Path $backend "scripts\worker_supervisor.py"
    if (-not (Test-Path $pythonw) -or -not (Test-Path $supervisor)) {
        Write-Host "[!!] worker supervisor not found - uploads will stay queued" -ForegroundColor Red
        return
    }
    Write-Host "[..] starting worker/beat supervisor (log: backend\logs\supervisor.log)"
    # Create the process through WMI so it is fully detached: it must not
    # inherit this shell's stdout (that keeps a console/pipeline open forever)
    # and it must survive after this script exits.
    $commandLine = '"{0}" "{1}"' -f $pythonw, $supervisor
    $created = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
        CommandLine      = $commandLine
        CurrentDirectory = $backend
    }
    if ($created.ReturnValue -ne 0) {
        Write-Host ("[!!] cannot start supervisor (Win32 error {0})" -f $created.ReturnValue) -ForegroundColor Red
        return
    }
    Start-Sleep -Seconds 5
    if (Get-Supervisor) {
        Write-Host "[ok] worker/beat supervisor is up" -ForegroundColor Green
    } else {
        Write-Host "[!!] supervisor did not stay up - see backend\logs\supervisor.log" -ForegroundColor Yellow
    }
}

function Show-Status {
    Write-Host ""
    Write-Host "DocuMind status" -ForegroundColor Cyan
    Write-Host ("  API        : " + $(if (Test-Port 8000) { "running  -> http://localhost:8000" } else { "stopped" }))
    Write-Host ("  Frontend   : " + $(if (Test-Port 5173) { "running  -> http://localhost:5173" } else { "stopped" }))
    Write-Host ("  Worker/beat: " + $(if (Get-Supervisor) { "running (supervised)" } else { "stopped - run start_documind.cmd" }))

    if (Test-Port 8000) {
        try {
            $quota = Invoke-RestMethod "http://127.0.0.1:8000/api/v1/health/ai-quota" -TimeoutSec 5
            $state = if ($quota.paused) { "PAUSED until next Bangkok midnight" } else { "active" }
            Write-Host ("  AI quota   : generation {0}/{1}, embedding {2}/{3} ({4})" -f $quota.generation.used, $quota.generation.limit, $quota.embedding.used, $quota.embedding.limit, $state)
        } catch {
            Write-Host "  AI quota   : API not answering yet" -ForegroundColor Yellow
        }
    }
    Write-Host ""
}

function Start-Project {
    Ensure-Docker

    Write-Host "[..] starting postgres, redis, s3mock"
    Push-Location $root
    try {
        & docker compose up -d postgres redis s3mock *> $null
        if ($LASTEXITCODE -ne 0) {
            throw "docker compose up failed. Is Docker Desktop running?"
        }
    } finally {
        Pop-Location
    }

    foreach ($port in 5432, 6379, 9090) {
        if (-not (Wait-Port $port 90)) {
            throw "Service on port $port did not start. Check: docker compose ps"
        }
    }
    Write-Host "[ok] infrastructure is up" -ForegroundColor Green

    if (-not (Test-Path $python)) {
        throw "Python venv not found: $python (create it with python -m venv .venv and pip install -r requirements.txt)"
    }

    Write-Host "[..] applying database migrations"
    Push-Location $backend
    try {
        $attempt = 0
        do {
            $attempt++
            & $python -m alembic upgrade head
            if ($LASTEXITCODE -eq 0) { break }
            if ($attempt -ge 5) { throw "alembic upgrade head failed" }
            Start-Sleep -Seconds 3
        } while ($true)
    } finally {
        Pop-Location
    }
    Write-Host "[ok] database is up to date" -ForegroundColor Green

    New-Item -ItemType Directory -Force -Path $logs | Out-Null

    if (Test-Port 8000) {
        Write-Host "[ok] API already running on port 8000" -ForegroundColor Green
    } else {
        Write-Host "[..] starting API (log: backend\logs\api.log)"
        $apiCommand = '"{0}" -m uvicorn app.main:app --host 127.0.0.1 --port 8000' -f $python
        Start-Process -FilePath "cmd.exe" -ArgumentList "/c", $apiCommand -WorkingDirectory $backend `
            -RedirectStandardOutput (Join-Path $logs "api.log") `
            -RedirectStandardError (Join-Path $logs "api.err.log") -WindowStyle Hidden
    }

    if (Test-Port 5173) {
        Write-Host "[ok] frontend already running on port 5173" -ForegroundColor Green
    } else {
        if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
            Write-Host "[..] installing frontend dependencies (first run)"
            Push-Location $frontend
            try {
                & npm.cmd install
                if ($LASTEXITCODE -ne 0) { throw "npm install failed" }
            } finally {
                Pop-Location
            }
        }
        Write-Host "[..] starting frontend (log: backend\logs\frontend.log)"
        Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "npm.cmd run dev -- --host 127.0.0.1 --port 5173" `
            -WorkingDirectory $frontend `
            -RedirectStandardOutput (Join-Path $logs "frontend.log") `
            -RedirectStandardError (Join-Path $logs "frontend.err.log") -WindowStyle Hidden
    }

    if (-not (Wait-Port 8000 60)) { throw "API did not start. See backend\logs\api.err.log" }
    if (-not (Wait-Http "http://127.0.0.1:8000/api/v1/health" 60)) {
        throw "API is listening but /health does not answer. See backend\logs\api.err.log"
    }
    if (-not (Wait-Port 5173 60)) { throw "Frontend did not start. See backend\logs\frontend.err.log" }

    Start-Supervisor

    Write-Host "[ok] API ready: http://localhost:8000/docs" -ForegroundColor Green
    Write-Host "[ok] Frontend ready: http://localhost:5173" -ForegroundColor Green
    Show-Status
}

function Stop-Dev {
    foreach ($port in 8000, 5173) {
        if (Test-Port $port) {
            Stop-Port $port
            $name = if ($port -eq 8000) { "API" } else { "frontend" }
            Write-Host "[ok] stopped $name" -ForegroundColor Green
        }
    }
}

switch ($Action) {
    "start" { Start-Project }
    "stop" {
        Stop-Dev
        Show-Status
    }
    "stop-all" {
        Stop-Dev
        # Kill the supervisor first, then worker/beat: a forced kill of the
        # supervisor cannot stop its children itself.
        Get-Supervisor | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Get-CeleryProcesses | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Write-Host "[ok] stopped worker/beat supervisor" -ForegroundColor Green
        Push-Location $root
        try {
            & docker compose stop *> $null
        } finally {
            Pop-Location
        }
        Write-Host "[ok] stopped containers (data is kept)" -ForegroundColor Green
        Show-Status
    }
    "status" { Show-Status }
}
