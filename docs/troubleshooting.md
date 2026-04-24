# Troubleshooting

Häufige Probleme und ihre Lösungen.

---

## 1. Kühlschrank kann den Server nicht erreichen

**Symptom:** Tizen-Browser zeigt „Seite kann nicht geladen werden" oder eine Zeitüberschreitung.

**Ursachen & Lösungen:**

- **IP-Adresse hat sich geändert.** Die meisten Router vergeben DHCP-Leases für 24 h. Starte `python scripts/check_connection.py` — dort wird die aktuelle IP angezeigt. Trage sie im Tizen-Browser neu ein. Dauerhafte Lösung: im Router eine **statische DHCP-Reservierung** für den PC eintragen.
- **Firewall blockiert Port 8080/6080.**
  - macOS: Systemeinstellungen → Netzwerk → Firewall → Python-Prozess eingehende Verbindungen erlauben.
  - Linux: `sudo ufw allow 8080/tcp && sudo ufw allow 6080/tcp`
  - Windows: Windows Defender Firewall → Eingehende Regeln → Port 8080 + 6080 für TCP freigeben.
- **PC und Kühlschrank in unterschiedlichen Netzen** (z. B. 2.4-GHz-Gast-WLAN vs. 5-GHz-Hauptnetz). Beide Geräte müssen im **selben Subnetz** sein.

---

## 2. Stream bricht ständig ab

**Symptom:** Status-Badge wechselt ständig zwischen „Verbunden" und „Getrennt".

**Ursachen & Lösungen:**

- **WLAN-Interferenz / schwaches Signal.** Stelle den PC möglichst nah an den Router. Wechsle auf 5 GHz wenn möglich.
- **VNC-Server bricht ab.** Prüfe `relay.log` im Projekt-Root auf wiederholte `restarting`-Meldungen. Der Supervisor startet ihn automatisch neu, aber die Ursache (OOM, fehlende Permission) solltest du beheben.
- **Samsung Family Hub geht in Standby.** Der Tizen-Browser schließt Verbindungen nach Inaktivität. Tippe den Bildschirm an, um ihn wach zu halten.
- **Reconnect-Intervall zu aggressiv.** Erhöhe `reconnect_interval` in `server/config.yaml` von 5 auf 10–15 Sekunden.

---

## 3. AirPlay-Stream erreicht den PC nicht

**Symptom:** UxPlay/AirServer zeigt kein Fenster, iPhone findet den Empfänger nicht.

**Ursachen & Lösungen:**

- **iPhone und PC in unterschiedlichen WLANs.** AirPlay braucht Bonjour/mDNS im selben Subnetz. Das ist häufig der **WLAN-Konflikt mit der Drohne** — siehe [setup_guide.md](setup_guide.md#schritt-6--wlan-konflikt-umgehen) Lösungsweg A.
- **UxPlay nicht gestartet.** UxPlay läuft im Vordergrund und muss manuell gestartet werden: `uxplay -n "Drone-Mac"`. Das Setup-Skript installiert nur die Binary.
- **AirServer ohne gültige Lizenz läuft nur im Testmodus** und schließt sich nach 7 Tagen.
- **mDNS geblockt.** Einige Unternehmens-Router oder Mesh-Systeme (z. B. Ubiquiti UniFi mit „IGMP Snooping") blockieren Multicast-Traffic. In den Router-Einstellungen „mDNS reflector" oder „Multicast across VLANs" aktivieren.

---

## 4. Tizen-Browser zeigt Fehler

**Symptom:** Die Viewer-Seite lädt, aber das Bild bleibt schwarz oder es erscheint eine JavaScript-Fehlermeldung.

**Ursachen & Lösungen:**

- **Tizen-Version zu alt (< 4.0).** Der Tizen-Browser unterstützt ES-Module erst ab Tizen 5 (~2020). Ältere Kühlschränke brauchen den UMD-Build von noVNC. Lösung: In `web/index.html` die Zeile
  ```html
  <script type="module" src="/viewer.js"></script>
  ```
  ersetzen durch
  ```html
  <script src="https://cdn.jsdelivr.net/npm/@novnc/novnc@1.4.0/core/rfb.js"></script>
  <script src="/viewer-umd.js"></script>
  ```
  und `viewer.js` entsprechend anpassen (siehe noVNC-Readme für das UMD-Pattern).
- **WebSocket-Verbindung wird geblockt.** Prüfe im Tizen-Browser mit der URL `http://<IP>:8080/health` ob HTTP überhaupt funktioniert. Wenn ja, aber WebSocket nicht: Firewall/Router prüft vermutlich `ws://`-Traffic.
- **Cache-Problem.** Im Tizen-Browser: Einstellungen → Browser-Daten löschen.

---

## 5. VNC-Server startet nicht

**Symptom:** `relay.log` enthält „x11vnc not found" oder „tvnserver failed to start".

**Ursachen & Lösungen:**

- **macOS:** Screen Sharing ist **nicht** aktiviert. Systemeinstellungen → Allgemein → Teilen → Bildschirmfreigabe einschalten. Ohne diesen Schritt lauscht niemand auf Port 5900.
- **macOS:** Du hast Screen-Recording-Permission für das Terminal/den Prozess nicht erteilt. Systemeinstellungen → Datenschutz & Sicherheit → Bildschirm­aufnahme → Terminal hinzufügen.
- **Linux:** `x11vnc` fehlt, oder DISPLAY-Variable ist falsch. Prüfe `echo $DISPLAY` — sollte `:0` oder `:1` sein. Wenn du dich per SSH verbindest, musst du `DISPLAY=:0 bash scripts/start.sh` setzen.
- **Linux / Wayland-Systeme (Ubuntu 22.04+):** x11vnc funktioniert nicht unter Wayland. Logge dich stattdessen in eine X11-Session ein (am Login-Screen „Ubuntu on Xorg").
- **Windows:** TightVNC-Dienst hat keine Berechtigung, sich auf der Konsolen-Session einzuhängen. TightVNC Server-Fenster öffnen → „Configuration" → „Access Control" richtig einstellen.

---

## 6. Allgemeine Diagnose

Wenn du nicht weiterkommst:

```bash
python scripts/check_connection.py
tail -f relay.log
```

`relay.log` im Projekt-Root enthält alle Logs vom Supervisor, VNC und websockify. Kopiere auffällige Zeilen in ein GitHub-Issue.
