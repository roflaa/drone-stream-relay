#!/usr/bin/env python3
"""
Diagnostic check for drone-stream-relay.

Runs a coloured checklist:
  - HTTP /health reachable on the web port?
  - TCP connect to the noVNC WebSocket port?
  - TCP connect to the local VNC port?
And prints the URL the fridge browser should open.
"""

from __future__ import annotations

import argparse
import socket
import sys
from pathlib import Path

import yaml

try:
    import requests
except ImportError:
    print("requests not installed — run: pip install -r server/requirements.txt")
    sys.exit(2)


# ---- ANSI colours (disabled if stdout is not a TTY) --------------------------
_IS_TTY = sys.stdout.isatty()


def _c(code: str, s: str) -> str:
    if not _IS_TTY:
        return s
    return f"\033[{code}m{s}\033[0m"


def ok(msg: str) -> None:
    print(f"  {_c('32', '✓')} {msg}")


def fail(msg: str) -> None:
    print(f"  {_c('31', '✗')} {msg}")


def info(msg: str) -> None:
    print(f"  {_c('36', 'ℹ')} {msg}")


# ---- checks ------------------------------------------------------------------

def check_tcp(host: str, port: int, label: str, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            ok(f"{label} reachable at {host}:{port}")
            return True
    except OSError as e:
        fail(f"{label} unreachable at {host}:{port} ({e})")
        return False


def check_health(host: str, port: int) -> bool:
    url = f"http://{host}:{port}/health"
    try:
        r = requests.get(url, timeout=3)
        if r.status_code == 200 and r.json().get("status") == "ok":
            ok(f"HTTP /health OK at {url}")
            return True
        fail(f"HTTP /health returned HTTP {r.status_code}: {r.text[:120]}")
        return False
    except requests.RequestException as e:
        fail(f"HTTP /health failed at {url} ({e})")
        return False


def get_lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Check drone-stream-relay state")
    parser.add_argument(
        "--config",
        default=str(Path(__file__).resolve().parent.parent / "server" / "config.yaml"),
    )
    parser.add_argument("--host", default="127.0.0.1", help="Relay host to probe")
    args = parser.parse_args()

    cfg_path = Path(args.config)
    if not cfg_path.exists():
        fail(f"Config not found: {cfg_path}")
        return 1
    with open(cfg_path, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}

    web_port = cfg.get("server", {}).get("web_port", 8080)
    novnc_port = cfg.get("server", {}).get("novnc_port", 6080)
    vnc_port = cfg.get("server", {}).get("vnc_port", 5900)

    print(_c("1;34", "\nDrone Stream Relay — Connection Check"))
    print(_c("2", "-" * 42))

    host = args.host
    results = [
        check_health(host, web_port),
        check_tcp(host, novnc_port, "noVNC WebSocket"),
        check_tcp(host, vnc_port, "VNC server"),
    ]

    print(_c("2", "-" * 42))
    lan_ip = get_lan_ip()
    info(f"Fridge URL: http://{lan_ip}:{web_port}")

    if all(results):
        ok("All checks passed")
        return 0
    fail("One or more checks failed — see docs/troubleshooting.md")
    return 1


if __name__ == "__main__":
    sys.exit(main())
