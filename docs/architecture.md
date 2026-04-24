# Architecture

## Why noVNC?

The fridge-side device (Samsung Family Hub, Tizen browser) is a fixed target we cannot install software on. It can run JavaScript and WebSockets. The PC-side device needs to forward a **live video** from whatever window receives the AirPlay mirror.

Three options were evaluated:

| Approach | Pros | Cons |
|---|---|---|
| **noVNC** (chosen) | Works out-of-the-box with existing VNC servers. Source-agnostic (any AirPlay receiver works, because VNC captures the whole desktop). Mature Tizen support via the noVNC CDN build. | Latency 1–3 s. Video compression optimised for desktops, not fluid video. |
| MJPEG screen capture | Lower latency, simpler server (just `mss` + multipart HTTP). | One more moving part per platform (screen capture API differs Mac/Linux/Win). No user interaction sent back. |
| HLS / WebRTC relay via ffmpeg | Best video quality. | Tizen browser has partial HLS support; WebRTC ICE/STUN infrastructure is overkill for a LAN-only feed. |

noVNC was chosen because it decouples capture (VNC on the server) from transport (WebSocket) and rendering (browser canvas), and because Samsung has shipped WebSocket + canvas in Tizen since 2018.

## Data flow

```
[HS360E Drone]
      │  2.4 / 5 GHz WiFi (proprietary)
      ▼
[iPhone / Android running HS Fly]
      │  AirPlay (screen mirror)
      ▼
[PC/Mac — AirPlay receiver: UxPlay / AirServer]
      │  pixels rendered in a window on the desktop
      ▼
[VNC server — x11vnc / macOS Screen Sharing / TightVNC]
      │  RFB protocol on TCP :5900 (localhost only)
      ▼
[websockify]     ── relay_server.py supervises this process
      │  RFB-over-WebSocket on TCP :6080 (LAN)
      ▼
[Flask web server]  ── serves /, /health, /config.json on TCP :8080
      │  HTTP on :8080 delivers index.html + viewer.js + style.css
      ▼
[Samsung Family Hub — Tizen browser]
      - fetches /config.json to learn the noVNC port
      - opens ws://<PC>:6080/ from viewer.js
      - noVNC 1.4.0 renders frames into a <canvas>
```

## Port allocation

| Port | Direction     | Purpose                                      |
|------|---------------|----------------------------------------------|
| 5900 | localhost     | RFB from VNC server, never exposed to LAN    |
| 6080 | LAN           | WebSocket proxy (websockify → VNC)           |
| 8080 | LAN           | HTTP: viewer page + /health + /config.json   |

The fridge only needs to reach **8080** and **6080**. 5900 is intentionally localhost-only; exposing it would allow LAN clients to bypass the WebSocket layer.

## Process model

```
relay_server.py (main process)
├── FlaskThread — werkzeug make_server, serves web/ and /health
├── ManagedProcess("websockify")  — subprocess, restarted on exit
└── ManagedProcess("x11vnc" | "tightvnc")  — subprocess, restarted on exit
   (omitted on macOS — Screen Sharing is a launchd-managed daemon)
```

The supervisor polls each subprocess every 2 s via `proc.poll()`. If a child has exited and `auto_restart: true` is set (default), it is relaunched.

## Shutdown

`SIGINT` / `SIGTERM` sets a `threading.Event` that the supervisor loop watches. On shutdown each subprocess receives `terminate()` with a 5-second timeout, then `kill()` as a fallback. The Flask thread is told to `srv.shutdown()` so the `werkzeug` server exits cleanly.

## Latency budget

Typical observed end-to-end latency (drone camera → canvas on the fridge):

| Hop                         | Latency       |
|-----------------------------|---------------|
| Drone → phone (proprietary) | 150–400 ms    |
| Phone → PC (AirPlay)        | 80–200 ms     |
| PC desktop → VNC frame      | 40–100 ms     |
| VNC → WebSocket → canvas    | 30–80 ms      |
| **Total**                   | **≈ 0.3–0.8 s** |

This is good enough for line-of-sight piloting but not for fast FPV manoeuvres near obstacles.

## Extending

- **Multiple viewers:** Flask and websockify already handle multiple concurrent connections. Every device on the LAN that opens `http://<PC>:8080` sees the same feed.
- **Viewer-only mode:** Set `state.rfb.viewOnly = true` in `web/viewer.js` to ignore touch input on the fridge — recommended for child-proofing.
- **Password protection:** Set `vnc.password` in `config.yaml`; the viewer will request it automatically.
- **Different capture source:** Because the architecture is desktop-agnostic, any app (OBS window, Miracast receiver, HDMI capture card bound to a windowed viewer) works as long as it renders to the PC desktop.
