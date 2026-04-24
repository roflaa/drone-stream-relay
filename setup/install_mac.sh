#!/usr/bin/env bash
# Install dependencies for drone-stream-relay on macOS.
# Installs UxPlay (open-source AirPlay receiver) and Python dependencies.
# The built-in Screen Sharing is used as the VNC server — enable it manually
# in System Settings → General → Sharing.

set -euo pipefail

log()  { printf "\033[1;34m==>\033[0m %s\n" "$*"; }
warn() { printf "\033[1;33m[warn]\033[0m %s\n" "$*" >&2; }
err()  { printf "\033[1;31m[err]\033[0m %s\n" "$*" >&2; }

if [[ "$(uname -s)" != "Darwin" ]]; then
  err "This script is for macOS. Use install_linux.sh or install_windows.ps1."
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# --- Homebrew -----------------------------------------------------------------
if ! command -v brew >/dev/null 2>&1; then
  log "Installing Homebrew"
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  # Load brew into current shell for subsequent commands.
  if [[ -d /opt/homebrew/bin ]]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [[ -d /usr/local/bin ]]; then
    eval "$(/usr/local/bin/brew shellenv)"
  fi
else
  log "Homebrew already installed"
fi

# --- UxPlay (AirPlay receiver) -----------------------------------------------
if ! command -v uxplay >/dev/null 2>&1; then
  log "Installing UxPlay via brew"
  brew install uxplay
else
  log "UxPlay already installed"
fi

# --- Python 3 -----------------------------------------------------------------
if ! command -v python3 >/dev/null 2>&1; then
  log "Installing Python 3"
  brew install python
else
  log "Python 3 already installed ($(python3 --version))"
fi

# --- Virtualenv + Python deps -------------------------------------------------
VENV_DIR="$PROJECT_ROOT/venv"
if [[ ! -d "$VENV_DIR" ]]; then
  log "Creating virtualenv at $VENV_DIR"
  python3 -m venv "$VENV_DIR"
fi

# shellcheck source=/dev/null
source "$VENV_DIR/bin/activate"
log "Installing Python dependencies"
pip install --upgrade pip
pip install -r "$PROJECT_ROOT/server/requirements.txt"
deactivate

# --- Screen Sharing hint ------------------------------------------------------
cat <<'EOF'

--------------------------------------------------------------------
 Manual step required: enable built-in VNC on macOS
--------------------------------------------------------------------
 1. Open System Settings → General → Sharing
 2. Turn on "Screen Sharing"
 3. Click the (i) icon → "Computer Settings…"
 4. Enable "VNC viewers may control screen with password"
    and set a password (add it to server/config.yaml → vnc.password)
 5. Grant Terminal/your VNC app "Screen Recording" permission under
    System Settings → Privacy & Security → Screen Recording

 Start UxPlay in a separate terminal window before streaming:
   uxplay -n "Drone-Mac"

 Start the relay:
   bash scripts/start.sh
--------------------------------------------------------------------
EOF
log "macOS setup complete"
