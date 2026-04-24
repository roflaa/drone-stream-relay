# drone-stream-relay 🚁

Stream the live camera feed of a **Holy Stone HS360E** GPS drone to a **Samsung Family Hub** fridge display — wirelessly, with no hardware modifications.

> Full German setup guide: [`docs/setup_guide.md`](docs/setup_guide.md)

---

## Architecture

```
[HS360E Drone] ──(proprietary WiFi)──► [iPhone + HS Fly App]
                                              │
                                         (AirPlay)
                                              ▼
                                  [PC/Mac — UxPlay / AirServer]
                                  [noVNC Server  :6080        ]
                                  [Web Server    :8080        ]
                                              │
                                        (Home WiFi)
                                              ▼
                          [Samsung Family Hub — Tizen browser]
                          [ opens http://192.168.x.x:8080    ]
                          [          Live Drone View 🚁       ]
```

The PC captures the AirPlay-mirrored phone screen via a VNC server, `websockify` bridges VNC to WebSocket, and a Flask web server delivers a Tizen-friendly noVNC viewer to the fridge browser.

---

## Quickstart

```bash
git clone https://github.com/<your-user>/drone-stream-relay.git
cd drone-stream-relay

# macOS
bash setup/install_mac.sh

# Linux / Raspberry Pi
bash setup/install_linux.sh

# Windows (PowerShell as admin)
powershell -ExecutionPolicy Bypass -File setup\install_windows.ps1

# start the relay
bash scripts/start.sh        # macOS / Linux
scripts\start.bat            # Windows
```

The server logs the URL to open on the fridge:

```
==============================================================
  Open on fridge browser:  http://192.168.1.42:8080
  Health endpoint:         http://192.168.1.42:8080/health
  Stop with Ctrl+C
==============================================================
```

Open that URL in the Tizen browser on the Family Hub and bookmark it.

---

## Requirements

**Hardware**

- Holy Stone HS360E drone
- iPhone (or Android) running the HS Fly app
- PC/Mac in the same LAN as the fridge
- Samsung Family Hub with Tizen browser (2018+ models)

**Software**

- Python 3.9+
- macOS 12+ / Linux with X11 / Windows 10+
- An AirPlay receiver on the PC:
  - **UxPlay** (open source, macOS/Linux) — installed automatically by the setup script
  - **AirServer** or **Reflector 4** (commercial, Windows) — purchased separately

---

## Configuration

Edit `server/config.yaml`:

```yaml
server:
  host: "0.0.0.0"
  web_port: 8080
  novnc_port: 6080
  vnc_port: 5900

vnc:
  password: ""          # set a password for LAN safety

auto_restart: true
reconnect_interval: 5   # seconds the viewer waits before retrying
```

---

## Known issue — WiFi conflict ⚠️

The HS360E forces its controlling device (phone/tablet) onto its own WiFi hotspot. The phone leaves your home WiFi, and **AirPlay breaks** because the phone and PC are no longer on the same subnet.

**Workaround:** use a **second device** (old Android tablet, spare iPhone) as the drone controller. That device connects to the drone and mirrors its screen via AirPlay/Miracast to the PC. Your main phone stays on home WiFi.

Details and alternative workarounds: [`docs/setup_guide.md` → Schritt 6](docs/setup_guide.md#schritt-6--wlan-konflikt-umgehen).

---

## Troubleshooting

```bash
python scripts/check_connection.py
tail -f relay.log
```

See [`docs/troubleshooting.md`](docs/troubleshooting.md) for the full list of scenarios.

---

## Contributing

Pull requests welcome. Please keep the Tizen-Chromium compatibility constraint in mind — target **Chromium 56+** (no optional chaining, no service workers).

---

## License

MIT — see [LICENSE](LICENSE).

---

## Projektübersicht (Deutsch)

Zeigt das Live-Bild der Holy Stone HS360E Drohne auf dem Samsung Family Hub Kühlschrank. Voraussetzungen und Schritt-für-Schritt-Anleitung findest du unter [`docs/setup_guide.md`](docs/setup_guide.md). Fehlerbehebung unter [`docs/troubleshooting.md`](docs/troubleshooting.md). Technische Hintergründe in [`docs/architecture.md`](docs/architecture.md).
