#!/usr/bin/env python3
"""
Drone Stream Relay Server.

Supervises three components so the Samsung Family Hub browser can view the
AirPlay-mirrored drone feed:

  1. Platform-specific VNC server (captures the desktop with the AirPlay window)
  2. websockify: WebSocket-to-TCP proxy translating noVNC traffic into RFB
  3. Flask web server: delivers the Tizen-optimised viewer page + /health

Cross-platform (macOS, Linux, Windows). Python 3.9+.
"""

from __future__ import annotations

import argparse
import logging
import os
import platform
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml
from flask import Flask, jsonify, send_from_directory
from werkzeug.serving import make_server

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = PROJECT_ROOT / "web"

DEFAULT_CONFIG = {
    "server": {
        "host": "0.0.0.0",
        "web_port": 8080,
        "novnc_port": 6080,
        "vnc_port": 5900,
    },
    "vnc": {
        "display": ":1",
        "width": 1920,
        "height": 1080,
        "depth": 24,
        "password": "",
    },
    "logging": {"level": "INFO", "file": "relay.log"},
    "auto_restart": True,
    "reconnect_interval": 5,
}


# ---------- utilities ----------

def get_lan_ip() -> str:
    """Best-effort local LAN IP (the one the fridge browser should dial)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: Path) -> dict:
    if not path.exists():
        return dict(DEFAULT_CONFIG)
    with open(path, "r", encoding="utf-8") as fh:
        user_cfg = yaml.safe_load(fh) or {}
    return deep_merge(DEFAULT_CONFIG, user_cfg)


def setup_logging(cfg: dict) -> None:
    level = getattr(logging, cfg["logging"]["level"].upper(), logging.INFO)
    log_path = PROJECT_ROOT / cfg["logging"]["file"]
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    logging.basicConfig(
        level=level,
        format=fmt,
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


# ---------- supervised subprocess ----------

@dataclass
class ManagedProcess:
    name: str
    argv: list
    env: Optional[dict] = None
    cwd: Optional[str] = None
    proc: Optional[subprocess.Popen] = None

    def start(self) -> None:
        log = logging.getLogger(self.name)
        log.info("Starting: %s", " ".join(self.argv))
        self.proc = subprocess.Popen(
            self.argv,
            env=self.env,
            cwd=self.cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        threading.Thread(target=self._pipe_output, daemon=True).start()

    def _pipe_output(self) -> None:
        log = logging.getLogger(self.name)
        assert self.proc and self.proc.stdout
        for line in self.proc.stdout:
            log.info(line.rstrip())

    def is_running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def stop(self, timeout: float = 5.0) -> None:
        if self.proc is None:
            return
        log = logging.getLogger(self.name)
        if self.proc.poll() is not None:
            return
        log.info("Terminating")
        try:
            self.proc.terminate()
            self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            log.warning("Terminate timed out, killing")
            self.proc.kill()
            self.proc.wait()


# ---------- VNC launch per platform ----------

def build_vnc_process(cfg: dict) -> Optional[ManagedProcess]:
    """
    Return a ManagedProcess for the VNC server, or None if the platform has a
    system-managed VNC (e.g. macOS Screen Sharing) that we only nudge to start.
    """
    system = platform.system()
    log = logging.getLogger("vnc.setup")

    if system == "Darwin":
        # macOS: toggle built-in Screen Sharing; no subprocess needed.
        log.info("macOS detected. Ensuring Screen Sharing is enabled.")
        try:
            subprocess.run(
                [
                    "sudo", "-n", "launchctl", "load", "-w",
                    "/System/Library/LaunchDaemons/com.apple.screensharing.plist",
                ],
                check=False,
                capture_output=True,
            )
        except FileNotFoundError:
            pass
        log.info(
            "On macOS, enable Screen Sharing in System Settings → General → "
            "Sharing, then set a VNC password via 'Computer Settings…'. "
            "Port %s must be reachable from localhost.",
            cfg["server"]["vnc_port"],
        )
        return None

    if system == "Linux":
        x11vnc = shutil.which("x11vnc")
        if not x11vnc:
            raise RuntimeError(
                "x11vnc not found. Run setup/install_linux.sh first."
            )
        # Mirror the *real* desktop (:0) so the AirPlay window is captured.
        display = os.environ.get("DISPLAY", ":0")
        argv = [
            x11vnc,
            "-display", display,
            "-rfbport", str(cfg["server"]["vnc_port"]),
            "-forever",
            "-shared",
            "-noxdamage",
            "-quiet",
        ]
        if cfg["vnc"]["password"]:
            argv += ["-passwd", cfg["vnc"]["password"]]
        else:
            argv += ["-nopw"]
        return ManagedProcess(name="x11vnc", argv=argv)

    if system == "Windows":
        # TightVNC installs tvnserver.exe and registers a service by default.
        tvn = shutil.which("tvnserver") or r"C:\Program Files\TightVNC\tvnserver.exe"
        if not Path(tvn).exists():
            raise RuntimeError(
                "TightVNC not found. Run setup/install_windows.ps1 first."
            )
        argv = [tvn, "-run"]
        return ManagedProcess(name="tightvnc", argv=argv)

    raise RuntimeError(f"Unsupported platform: {system}")


# ---------- websockify launch ----------

def build_websockify_process(cfg: dict) -> ManagedProcess:
    argv = [
        sys.executable, "-m", "websockify",
        "--heartbeat", "30",
        str(cfg["server"]["novnc_port"]),
        f"localhost:{cfg['server']['vnc_port']}",
    ]
    return ManagedProcess(name="websockify", argv=argv)


# ---------- Flask web server ----------

def build_flask_app(cfg: dict) -> Flask:
    app = Flask(__name__, static_folder=None)

    @app.route("/health")
    def health():
        return jsonify(
            status="ok",
            web_port=cfg["server"]["web_port"],
            novnc_port=cfg["server"]["novnc_port"],
            vnc_port=cfg["server"]["vnc_port"],
            lan_ip=get_lan_ip(),
            reconnect_interval=cfg["reconnect_interval"],
        )

    @app.route("/")
    def index():
        return send_from_directory(str(WEB_DIR), "index.html")

    @app.route("/<path:fname>")
    def static_file(fname: str):
        # Only serve files that actually exist in web/ — no directory traversal.
        target = (WEB_DIR / fname).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())):
            return "Not found", 404
        if not target.is_file():
            return "Not found", 404
        return send_from_directory(str(WEB_DIR), fname)

    @app.route("/config.json")
    def config_json():
        # Runtime config exposed to the viewer (ports + reconnect interval).
        return jsonify(
            novnc_port=cfg["server"]["novnc_port"],
            reconnect_interval=cfg["reconnect_interval"],
            has_password=bool(cfg["vnc"]["password"]),
        )

    return app


class FlaskThread(threading.Thread):
    def __init__(self, app: Flask, host: str, port: int) -> None:
        super().__init__(daemon=True)
        self.srv = make_server(host, port, app, threaded=True)
        self.ctx = app.app_context()
        self.ctx.push()

    def run(self) -> None:
        self.srv.serve_forever()

    def shutdown(self) -> None:
        self.srv.shutdown()


# ---------- supervisor loop ----------

class Supervisor:
    def __init__(self, cfg: dict) -> None:
        self.cfg = cfg
        self.stop_flag = threading.Event()
        self.processes: list[ManagedProcess] = []
        self.flask_thread: Optional[FlaskThread] = None

    def start(self) -> None:
        log = logging.getLogger("supervisor")

        vnc = build_vnc_process(self.cfg)
        if vnc is not None:
            vnc.start()
            self.processes.append(vnc)
            # Give VNC a moment to bind its port before websockify dials it.
            time.sleep(1.5)

        ws = build_websockify_process(self.cfg)
        ws.start()
        self.processes.append(ws)

        app = build_flask_app(self.cfg)
        self.flask_thread = FlaskThread(
            app,
            self.cfg["server"]["host"],
            self.cfg["server"]["web_port"],
        )
        self.flask_thread.start()

        ip = get_lan_ip()
        port = self.cfg["server"]["web_port"]
        banner = (
            "\n"
            "==============================================================\n"
            f"  Open on fridge browser:  http://{ip}:{port}\n"
            f"  Health endpoint:         http://{ip}:{port}/health\n"
            "  Stop with Ctrl+C\n"
            "==============================================================\n"
        )
        log.info(banner)

    def run_forever(self) -> None:
        log = logging.getLogger("supervisor")
        while not self.stop_flag.is_set():
            if self.cfg.get("auto_restart", True):
                for p in self.processes:
                    if not p.is_running():
                        log.warning("%s exited, restarting", p.name)
                        p.start()
            self.stop_flag.wait(timeout=2.0)

    def shutdown(self) -> None:
        log = logging.getLogger("supervisor")
        log.info("Shutting down")
        self.stop_flag.set()
        for p in self.processes:
            p.stop()
        if self.flask_thread is not None:
            self.flask_thread.shutdown()


# ---------- main ----------

def main() -> int:
    parser = argparse.ArgumentParser(description="Drone Stream Relay supervisor")
    parser.add_argument(
        "--config",
        default=str(Path(__file__).with_name("config.yaml")),
        help="Path to config.yaml",
    )
    args = parser.parse_args()

    cfg = load_config(Path(args.config))
    setup_logging(cfg)

    log = logging.getLogger("main")
    log.info("Platform: %s", platform.platform())
    log.info("Config loaded from %s", args.config)

    sup = Supervisor(cfg)

    def handle_signal(signum, _frame):
        log.info("Received signal %s", signum)
        sup.shutdown()

    signal.signal(signal.SIGINT, handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_signal)

    try:
        sup.start()
        sup.run_forever()
    except Exception:
        log.exception("Fatal error in supervisor")
        sup.shutdown()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
