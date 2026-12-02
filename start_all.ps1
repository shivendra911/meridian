# ============================================================
#  Meridian Central Intelligence Platform — Unified Launcher
#  Starts all 5 services + optional Ollama in separate windows
#  Usage:  .\start_all.ps1
#          .\start_all.ps1 -SkipPlaceflow   (skip Placeflow)
#          .\start_all.ps1 -WithOllama      (also start local Ollama)
# ============================================================

param(
    [switch]$SkipPlaceflow,
    [switch]$WithOllama,
    [switch]$SkipFrontends
)

$REPO         = "c:\Users\shive\projects\mongoca2"
$SCRAPPER_DIR = "c:\Users\shive\projects\Scrapper"
$VENV         = "$SCRAPPER_DIR\.venv\Scripts"
$PF_VENV      = "$REPO\placeflow\.venv\Scripts"
$PID_FILE     = Join-Path $REPO ".meridian_pids.json"
$pids         = @{}

# Color helpers
function Write-Header { param($msg) Write-Host "`n$msg" -ForegroundColor Cyan }
function Write-Ok     { param($msg) Write-Host "  ✓ $msg" -ForegroundColor Green }
function Write-Warn   { param($msg) Write-Host "  ⚠ $msg" -ForegroundColor Yellow }
function Write-Err    { param($msg) Write-Host "  ✗ $msg" -ForegroundColor Red }

Write-Header "==================================================="
Write-Header "   Meridian Central Job Intelligence Platform"
Write-Header "==================================================="

# ------------------------------------------------------------------
# 1.  Market Service / Scrapper  →  Port 8010
# ------------------------------------------------------------------
Write-Header "[1/5] Market Service (Scrapper) → http://localhost:8010"
if (Test-Path "$VENV\uvicorn.exe") {
    $p = Start-Process powershell -PassThru -ArgumentList @(
        "-NoExit", "-Command",
        "`$Host.UI.RawUI.WindowTitle = 'Meridian: Market Service (8010)'; " +
        "Write-Host 'Market Service (8010)' -ForegroundColor Cyan; " +
        "& '$VENV\uvicorn.exe' app.main:app --app-dir '$SCRAPPER_DIR' --host 127.0.0.1 --port 8010 --reload"
    ) -WindowStyle Normal
    $pids["market_service"] = $p.Id
    Write-Ok "Market Service window launched (port 8010)"
} else {
    Write-Err "Scrapper venv not found at $VENV"
}

Start-Sleep -Seconds 2

# ------------------------------------------------------------------
# 2.  Life Layer API  →  Port 8020
# ------------------------------------------------------------------
Write-Header "[2/5] Life Layer API → http://localhost:8020"
if (Test-Path "$VENV\uvicorn.exe") {
    $p = Start-Process powershell -PassThru -ArgumentList @(
        "-NoExit", "-Command",
        "`$Host.UI.RawUI.WindowTitle = 'Meridian: Life Layer API (8020)'; " +
        "Write-Host 'Life Layer API (8020)' -ForegroundColor Cyan; " +
        "Set-Location '$REPO'; " +
        "`$env:PYTHONPATH='life/api'; " +
        "& '$VENV\uvicorn.exe' app.main:app --app-dir '$REPO\life\api' --host 127.0.0.1 --port 8020 --reload"
    ) -WindowStyle Normal
    $pids["life_api"] = $p.Id
    Write-Ok "Life Layer API window launched (port 8020)"
} else {
    Write-Err "Shared venv not found at $VENV"
}

Start-Sleep -Seconds 2

# ------------------------------------------------------------------
# 3.  Life Web (Admin + Student UI)  →  Port 5174
# ------------------------------------------------------------------
if (-not $SkipFrontends) {
    Write-Header "[3/5] Life Web UI → http://localhost:5174"
    if (Test-Path "$REPO\life\web\package.json") {
        $p = Start-Process powershell -PassThru -ArgumentList @(
            "-NoExit", "-Command",
            "`$Host.UI.RawUI.WindowTitle = 'Meridian: Life Web (5174)'; " +
            "Write-Host 'Life Web (5174)' -ForegroundColor Cyan; " +
            "Set-Location '$REPO'; npm --prefix life/web run dev"
        ) -WindowStyle Normal
        $pids["life_web"] = $p.Id
        Write-Ok "Life Web window launched (port 5174)"
    } else {
        Write-Err "life/web not found"
    }
}

# ------------------------------------------------------------------
# 4.  Placeflow Django  →  Port 8000
# ------------------------------------------------------------------
if (-not $SkipPlaceflow) {
    Write-Header "[4/5] Placeflow Django → http://localhost:8000"
    if (Test-Path "$PF_VENV\python.exe") {
        $p = Start-Process powershell -PassThru -ArgumentList @(
            "-NoExit", "-Command",
            "`$Host.UI.RawUI.WindowTitle = 'Meridian: Placeflow Django (8000)'; " +
            "Write-Host 'Placeflow Django (8000)' -ForegroundColor Cyan; " +
            "Set-Location '$REPO'; " +
            "& '$PF_VENV\python.exe' placeflow/manage.py runserver 127.0.0.1:8000"
        ) -WindowStyle Normal
        $pids["pf_django"] = $p.Id
        Write-Ok "Placeflow Django window launched (port 8000)"
    } else {
        Write-Warn "Placeflow venv not found at $PF_VENV — skipping"
    }

    # ------------------------------------------------------------------
    # 5.  Placeflow Frontend  →  Port 5173
    # ------------------------------------------------------------------
    if (-not $SkipFrontends) {
        Write-Header "[5/5] Placeflow Frontend → http://localhost:5173"
        if (Test-Path "$REPO\placeflow\frontend\package.json") {
            $p = Start-Process powershell -PassThru -ArgumentList @(
                "-NoExit", "-Command",
                "`$Host.UI.RawUI.WindowTitle = 'Meridian: Placeflow Frontend (5173)'; " +
                "Write-Host 'Placeflow Frontend (5173)' -ForegroundColor Cyan; " +
                "Set-Location '$REPO'; npm --prefix placeflow/frontend run dev"
            ) -WindowStyle Normal
            $pids["pf_frontend"] = $p.Id
            Write-Ok "Placeflow Frontend window launched (port 5173)"
        } else {
            Write-Warn "placeflow/frontend not found — skipping"
        }
    }
}

# ------------------------------------------------------------------
# 6.  Ollama (opt-in legacy local LLM; Gemini API is default)
# ------------------------------------------------------------------
if ($WithOllama) {
    Write-Header "[Optional] Ollama LLM → http://localhost:11434"
    $ollamaCmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($ollamaCmd) {
        # Only start if not already running
        $ollamaRunning = (Invoke-RestMethod "http://localhost:11434" -ErrorAction SilentlyContinue) -ne $null
        if (-not $ollamaRunning) {
            $p = Start-Process powershell -PassThru -ArgumentList @(
                "-NoExit", "-Command",
                "`$Host.UI.RawUI.WindowTitle = 'Meridian: Ollama ML (11434)'; ollama serve"
            ) -WindowStyle Minimized
            $pids["ollama"] = $p.Id
            Write-Ok "Ollama window launched (port 11434)"
        } else {
            Write-Ok "Ollama already running on port 11434"
        }
    } else {
        Write-Warn "ollama not found in PATH — ML scoring will use deterministic fallback"
    }
}

# Persist launched window PIDs so stop_all.ps1 can close them cleanly
if ($pids.Count -gt 0) {
    $pids | ConvertTo-Json | Set-Content -Path $PID_FILE -Encoding UTF8
}

# ------------------------------------------------------------------
#  Summary
# ------------------------------------------------------------------
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  All services launching in separate PowerShell windows." -ForegroundColor Cyan
Write-Host "  Wait ~5s for each to initialize before testing." -ForegroundColor Cyan
Write-Host "" -ForegroundColor Cyan
Write-Host "  Service URLs:" -ForegroundColor White
Write-Host "    Market Service API  http://localhost:8010/docs" -ForegroundColor Green
Write-Host "    Life Layer API      http://localhost:8020/api/docs" -ForegroundColor Green
Write-Host "    Life Web (Admin)    http://localhost:5174"       -ForegroundColor Green
Write-Host "    Placeflow Django    http://localhost:8000"       -ForegroundColor Green
Write-Host "    Placeflow Frontend  http://localhost:5173"       -ForegroundColor Green
Write-Host "    Ollama ML           http://localhost:11434"      -ForegroundColor DarkGray
Write-Host "" -ForegroundColor Cyan
Write-Host "  To stop all:  .\stop_all.ps1" -ForegroundColor Yellow
Write-Host "  To run tests: .\run_tests.ps1" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Cyan
