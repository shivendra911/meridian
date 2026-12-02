# ============================================================
#  Meridian Central Intelligence Platform — Graceful Stopper
#  Stops all running services gracefully (port + process tree)
#  Usage:  .\stop_all.ps1
#          .\stop_all.ps1 -IncludeOllama   (also stop Ollama)
#          .\stop_all.ps1 -SkipPlaceflow   (keep Placeflow running)
#          .\stop_all.ps1 -Force           (skip graceful wait)
# ============================================================

param(
    [switch]$SkipPlaceflow,
    [switch]$IncludeOllama,
    [switch]$Force,
    [int]$GraceSeconds = 4
)

$REPO      = "c:\Users\shive\projects\mongoca2"
$PID_FILE  = Join-Path $REPO ".meridian_pids.json"

function Write-Header { param($msg) Write-Host "`n$msg" -ForegroundColor Cyan }
function Write-Ok     { param($msg) Write-Host "  ✓ $msg" -ForegroundColor Green }
function Write-Warn   { param($msg) Write-Host "  ⚠ $msg" -ForegroundColor Yellow }
function Write-Err    { param($msg) Write-Host "  ✗ $msg" -ForegroundColor Red }

# Load tracked PowerShell window PIDs if start_all.ps1 created them
$trackedPids = @{}
if (Test-Path $PID_FILE) {
    try {
        $raw = Get-Content $PID_FILE -Raw | ConvertFrom-Json
        foreach ($prop in $raw.PSObject.Properties) {
            $trackedPids[$prop.Name] = [int]$prop.Value
        }
    } catch {
        # Ignore malformed pid file
    }
}

function Test-PortListening {
    param([int]$Port)
    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return ($null -ne $conns -and @($conns).Count -gt 0)
}

function Get-ServiceRootPid {
    param(
        [int]$Port,
        [string]$ServiceKey
    )

    # Prefer tracked window PID if it is still alive
    if ($trackedPids.ContainsKey($ServiceKey)) {
        $tPid = $trackedPids[$ServiceKey]
        if (Get-Process -Id $tPid -ErrorAction SilentlyContinue) {
            return $tPid
        }
    }

    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if (-not $conns) { return $null }

    $leafPid = ($conns | Select-Object -First 1).OwningProcess
    $currentPid = $leafPid

    # Walk up parent chain to catch uvicorn reloader / npm cmd wrapper / dedicated Meridian powershell window
    for ($i = 0; $i -lt 5; $i++) {
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$currentPid" -ErrorAction SilentlyContinue
        if (-not $proc -or -not $proc.ParentProcessId) { break }

        $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.ParentProcessId)" -ErrorAction SilentlyContinue
        if (-not $parent) { break }

        $pName = ($parent.Name).ToLower()
        $pCmd  = [string]$parent.CommandLine

        # Stop walking if parent is explorer / IDE / WindowsTerminal / unknown host
        if ($pName -in @("python.exe", "uvicorn.exe", "cmd.exe", "node.exe")) {
            $currentPid = [int]$parent.ProcessId
            continue
        }

        if ($pName -in @("powershell.exe", "pwsh.exe") -and (
            $pCmd -match "Meridian:" -or
            $pCmd -match "--port $Port" -or
            $pCmd -match "life/web" -or
            $pCmd -match "placeflow" -or
            $pCmd -match "ollama serve"
        )) {
            $currentPid = [int]$parent.ProcessId
            continue
        }

        break
    }

    return $currentPid
}

function Stop-ServiceGracefully {
    param(
        [string]$Key,
        [string]$Label,
        [int]$Port
    )

    $listening = Test-PortListening -Port $Port
    $trackedAlive = $trackedPids.ContainsKey($Key) -and (Get-Process -Id $trackedPids[$Key] -ErrorAction SilentlyContinue)

    if (-not $listening -and -not $trackedAlive) {
        Write-Host "  - $Label (port $Port): not running" -ForegroundColor DarkGray
        return "NOT_RUNNING"
    }

    $rootPid = Get-ServiceRootPid -Port $Port -ServiceKey $Key
    if (-not $rootPid) {
        Write-Warn "$Label (port $Port): listening, but process could not be resolved"
        return "FAILED"
    }

    if (-not $Force) {
        # 1. Try CloseMainWindow if it has a window (e.g., dedicated PowerShell window)
        $pObj = Get-Process -Id $rootPid -ErrorAction SilentlyContinue
        if ($pObj -and $pObj.MainWindowHandle -ne [IntPtr]::Zero) {
            $null = $pObj.CloseMainWindow()
        }

        # 2. Send graceful tree close (no /F)
        $null = & taskkill.exe /PID $rootPid /T 2>&1

        # 3. Wait up to GraceSeconds for port to close
        $deadline = (Get-Date).AddSeconds($GraceSeconds)
        while ((Get-Date) -lt $deadline) {
            if (-not (Test-PortListening -Port $Port)) {
                break
            }
            Start-Sleep -Milliseconds 250
        }
    }

    # 4. Fallback force kill on process tree + any lingering port owner
    if ((Test-PortListening -Port $Port) -or (Get-Process -Id $rootPid -ErrorAction SilentlyContinue)) {
        $null = & taskkill.exe /PID $rootPid /T /F 2>&1

        # Also check if any other PID is still holding the port
        $remaining = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        foreach ($conn in $remaining) {
            $null = & taskkill.exe /PID $conn.OwningProcess /T /F 2>&1
        }
        Start-Sleep -Milliseconds 300
    }

    if (-not (Test-PortListening -Port $Port)) {
        Write-Ok "$Label (port $Port): stopped"
        return "STOPPED"
    } else {
        Write-Err "$Label (port $Port): still listening"
        return "FAILED"
    }
}

Write-Header "==================================================="
Write-Header "   Stopping Meridian Platform Services"
Write-Header "==================================================="

$services = @(
    @{ Key = "life_web";       Label = "Life Web UI";              Port = 5174; IsPlaceflow = $false; IsOllama = $false },
    @{ Key = "life_api";       Label = "Life Layer API";           Port = 8020; IsPlaceflow = $false; IsOllama = $false },
    @{ Key = "market_service"; Label = "Market Service (Scrapper)";Port = 8010; IsPlaceflow = $false; IsOllama = $false },
    @{ Key = "pf_frontend";    Label = "Placeflow Frontend";       Port = 5173; IsPlaceflow = $true;  IsOllama = $false },
    @{ Key = "pf_django";      Label = "Placeflow Django";         Port = 8000; IsPlaceflow = $true;  IsOllama = $false },
    @{ Key = "ollama";         Label = "Ollama LLM";               Port = 11434; IsPlaceflow = $false; IsOllama = $true  }
)

$stoppedCount = 0
$failedCount  = 0

foreach ($svc in $services) {
    if ($svc.IsPlaceflow -and $SkipPlaceflow) {
        Write-Host "  - $($svc.Label) (port $($svc.Port)): skipped (-SkipPlaceflow)" -ForegroundColor DarkGray
        continue
    }
    if ($svc.IsOllama -and -not $IncludeOllama) {
        if (Test-PortListening -Port $svc.Port) {
            Write-Host "  - $($svc.Label) (port $($svc.Port)): left running (pass -IncludeOllama to stop)" -ForegroundColor DarkGray
        } else {
            Write-Host "  - $($svc.Label) (port $($svc.Port)): not running" -ForegroundColor DarkGray
        }
        continue
    }

    $result = Stop-ServiceGracefully -Key $svc.Key -Label $svc.Label -Port $svc.Port
    if ($result -eq "STOPPED") { $stoppedCount++ }
    elseif ($result -eq "FAILED") { $failedCount++ }
}

if (Test-Path $PID_FILE) {
    Remove-Item $PID_FILE -Force -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Done: $stoppedCount service(s) stopped, $failedCount failed." -ForegroundColor $(if ($failedCount -eq 0) { "Green" } else { "Red" })
Write-Host "  To start again: .\start_all.ps1" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Cyan

exit $(if ($failedCount -eq 0) { 0 } else { 1 })
