#!/usr/bin/env bash
# Install dependencies for drone-stream-relay on Linux (incl. Raspberry Pi).
# Detects apt/dnf/pacman and installs x11vnc + UxPlay + Python deps.
# Creates (but does not enable) a systemd --user service for autostart.

set -euo pipefail

log()  { printf "\033[1;34m==>\033[0m %s\n" "$*"; }
warn() { printf "\033[1;33m[warn]\033[0m %s\n" "$*" >&2; }
err()  { printf "\033[1;31m[err]\033[0m %s\n" "$*" >&2; }

if [[ "$(uname -s)" != "Linux" ]]; then
  err "This script is for Linux. Use install_mac.sh or install_windows.ps1."
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# --- detect package manager ---------------------------------------------------
if command -v apt-get >/dev/null 2>&1; then
  PM="apt"
elif command -v dnf >/dev/null 2>&1; then
  PM="dnf"
elif command -v pacman >/dev/null 2>&1; then
  PM="pacman"
else
  err "No supported package manager found (apt/dnf/pacman)."
  exit 1
fi
log "Detected package manager: $PM"

pkg_install() {
  case "$PM" in
    apt)    sudo apt-get install -y "$@" ;;
    dnf)    sudo dnf install -y "$@" ;;
    pacman) sudo pacman -S --noconfirm --needed "$@" ;;
  esac
}

# --- refresh indexes ----------------------------------------------------------
log "Refreshing package indexes"
case "$PM" in
  apt)    sudo apt-get update ;;
  dnf)    sudo dnf check-update || true ;;
  pacman) sudo pacman -Sy ;;
esac

# --- core packages ------------------------------------------------------------
log "Installing core packages (x11vnc, python3, pip, venv)"
case "$PM" in
  apt)    pkg_install x11vnc python3 python3-pip python3-venv ;;
  dnf)    pkg_install x11vnc python3 python3-pip ;;
  pacman) pkg_install x11vnc python python-pip ;;
esac

# --- UxPlay (AirPlay receiver) ------------------------------------------------
# Package availability varies; warn rather than failing if missing.
log "Installing UxPlay (open-source AirPlay receiver)"
if ! pkg_install uxplay 2>/dev/null; then
  warn "uxplay package not found in your repo."
  warn "Install manually from https://github.com/FDH2/UxPlay or your AUR helper."
fi

# --- Python virtualenv --------------------------------------------------------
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

# --- systemd user service (not enabled automatically) -------------------------
SYSTEMD_DIR="$HOME/.config/systemd/user"
mkdir -p "$SYSTEMD_DIR"
UNIT_FILE="$SYSTEMD_DIR/drone-stream-relay.service"

cat >"$UNIT_FILE" <<UNIT
[Unit]
Description=Drone Stream Relay (HS360E → Tizen fridge)
After=graphical-session.target
PartOf=graphical-session.target

[Service]
Type=simple
WorkingDirectory=$PROJECT_ROOT
ExecStart=$VENV_DIR/bin/python $PROJECT_ROOT/server/relay_server.py --config $PROJECT_ROOT/server/config.yaml
Restart=on-failure
RestartSec=5
Environment=DISPLAY=:0

[Install]
WantedBy=graphical-session.target
UNIT

log "systemd user unit written to $UNIT_FILE"
cat <<EOF

--------------------------------------------------------------------
 To enable autostart on login:
   systemctl --user daemon-reload
   systemctl --user enable --now drone-stream-relay.service

 Run it manually once to verify before enabling autostart:
   bash scripts/start.sh

 Start UxPlay in a separate terminal for AirPlay:
   uxplay -n "Drone-Linux"
--------------------------------------------------------------------
EOF
log "Linux setup complete"
