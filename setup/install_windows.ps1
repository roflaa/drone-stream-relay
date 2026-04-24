# Install dependencies for drone-stream-relay on Windows 10/11.
# Installs TightVNC + Python via winget, sets up a venv, and creates a
# Scheduled Task for autostart on user logon.
#
# UxPlay has no Windows build — AirServer or Reflector must be installed
# manually from https://www.airserver.com/

#Requires -Version 5.1
$ErrorActionPreference = "Stop"

function Log     { param($m) Write-Host "==> $m" -ForegroundColor Cyan }
function LogWarn { param($m) Write-Host "[warn] $m"  -ForegroundColor Yellow }
function LogErr  { param($m) Write-Host "[err] $m"   -ForegroundColor Red }

$ScriptDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir

# ---- winget check ------------------------------------------------------------
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    LogErr "winget not found. Install 'App Installer' from the Microsoft Store first."
    exit 1
}

# ---- Python 3 ----------------------------------------------------------------
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Log "Installing Python 3 via winget"
    winget install --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
    # Refresh PATH for the current session.
    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path","User")
} else {
    Log "Python already installed: $(python --version)"
}

# ---- TightVNC ---------------------------------------------------------------
$TightVnc = "C:\Program Files\TightVNC\tvnserver.exe"
if (-not (Test-Path $TightVnc)) {
    Log "Installing TightVNC via winget"
    winget install --id GlavSoft.TightVNC --silent --accept-package-agreements --accept-source-agreements
} else {
    Log "TightVNC already installed"
}

# ---- virtualenv + Python deps -----------------------------------------------
$VenvDir = Join-Path $ProjectRoot "venv"
if (-not (Test-Path $VenvDir)) {
    Log "Creating virtualenv at $VenvDir"
    python -m venv $VenvDir
}

$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
Log "Installing Python dependencies"
& $VenvPy -m pip install --upgrade pip
& $VenvPy -m pip install -r (Join-Path $ProjectRoot "server\requirements.txt")

# ---- Scheduled Task for autostart -------------------------------------------
$TaskName = "DroneStreamRelay"
$StartScript = Join-Path $ProjectRoot "scripts\start.bat"

if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    Log "Scheduled task '$TaskName' already exists — skipping"
} else {
    Log "Creating Scheduled Task '$TaskName' (runs on user logon)"
    $action   = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$StartScript`""
    $trigger  = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero)
    Register-ScheduledTask -TaskName $TaskName `
                           -Action $action `
                           -Trigger $trigger `
                           -Settings $settings `
                           -Description "Drone Stream Relay (HS360E -> Tizen fridge)" `
                           -RunLevel Limited | Out-Null
}

Write-Host ""
Write-Host "--------------------------------------------------------------------"
Write-Host " Manual steps still needed:"
Write-Host "   1. Start TightVNC Server from the Start menu and set a password."
Write-Host "      Put the same password in server\config.yaml (vnc.password)."
Write-Host "   2. Install AirServer or Reflector 4 as the AirPlay receiver:"
Write-Host "      https://www.airserver.com/ (no open-source option on Windows)"
Write-Host "   3. Run scripts\start.bat once manually to verify everything boots."
Write-Host "--------------------------------------------------------------------"
Log "Windows setup complete"
