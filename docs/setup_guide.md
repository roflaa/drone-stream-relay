# Einrichtungsanleitung (Deutsch)

Diese Anleitung führt dich Schritt für Schritt durch die Einrichtung von `drone-stream-relay`. Am Ende siehst du das Live-Bild deiner Holy Stone HS360E auf dem Samsung Family Hub.

## Voraussetzungen

- **Drohne:** Holy Stone HS360E mit voll geladenem Akku
- **Smartphone:** iPhone oder Android mit der **HS Fly** App installiert
- **PC/Mac:** im selben Heimnetz wie der Kühlschrank (macOS 12+, Linux mit X11, Windows 10/11)
- **Samsung Family Hub:** Modell mit Tizen-Browser (2018 oder neuer)
- **Heim-WLAN** (2.4 GHz oder 5 GHz)

---

## Schritt 1 — AirPlay-Empfänger auf dem PC einrichten

Das Smartphone spiegelt den HS-Fly-App-Bildschirm über AirPlay an den PC.

### macOS / Linux (kostenlos mit UxPlay)

UxPlay wird vom `install_mac.sh` bzw. `install_linux.sh` Skript automatisch installiert. Nach der Installation startest du UxPlay in einem separaten Terminal:

```bash
uxplay -n "Drone-Mac"
```

Auf dem iPhone wählst du in Kontrollzentrum → Bildschirmsynchronisierung den Eintrag **„Drone-Mac"** aus.

### Windows (AirServer oder Reflector)

UxPlay läuft nicht auf Windows. Du brauchst eine kommerzielle Lösung:

- **AirServer Universal** (~20 €) — https://www.airserver.com/
- **Reflector 4** (~18 €) — https://www.airsquirrels.com/reflector

Installiere das Programm, starte es und stelle sicher, dass es als AirPlay-Empfänger im Netz sichtbar ist.

---

## Schritt 2 — Relay-Server installieren

```bash
git clone https://github.com/<dein-user>/drone-stream-relay.git
cd drone-stream-relay
```

Plattformspezifisch ausführen:

- **macOS:** `bash setup/install_mac.sh`
- **Linux / Raspberry Pi:** `bash setup/install_linux.sh`
- **Windows:** `powershell -ExecutionPolicy Bypass -File setup\install_windows.ps1`

Die Skripte installieren:

- Python 3 + virtuelle Umgebung (`venv/`)
- VNC-Server (nur Linux/Windows — macOS nutzt Screen Sharing)
- UxPlay (macOS/Linux) als AirPlay-Empfänger
- Python-Abhängigkeiten aus `server/requirements.txt`

### VNC-Passwort setzen

Öffne `server/config.yaml` und trage unter `vnc.password` ein starkes Passwort ein. Dasselbe Passwort muss im VNC-Server hinterlegt sein:

- **macOS:** Systemeinstellungen → Allgemein → Teilen → Bildschirmfreigabe → „Computer­einstellungen…" → „VNC-Betrachter darf Bildschirm mit Kennwort steuern"
- **Linux:** `x11vnc -storepasswd` erstellt `~/.vnc/passwd` (optional, sonst `-nopw` wie das Startskript default)
- **Windows:** TightVNC-Server starten, Kennwort im Server-Fenster setzen

---

## Schritt 3 — Server starten

**macOS / Linux:**

```bash
bash scripts/start.sh
```

**Windows:**

```bat
scripts\start.bat
```

Im Terminal erscheint nach wenigen Sekunden ein Banner:

```
==============================================================
  Open on fridge browser:  http://192.168.1.42:8080
  Health endpoint:         http://192.168.1.42:8080/health
  Stop with Ctrl+C
==============================================================
```

Notiere die angezeigte IP — sie wird im nächsten Schritt gebraucht.

Zur Kontrolle kannst du in einem zweiten Terminal prüfen, ob alles läuft:

```bash
python scripts/check_connection.py
```

---

## Schritt 4 — URL im Family Hub Browser öffnen

1. Am Kühlschrank **Apps** öffnen → **Internet** (Tizen-Browser)
2. In die Adressleiste eintippen: `http://<deine-IP>:8080`
   Beispiel: `http://192.168.1.42:8080`
3. Nach ein paar Sekunden erscheint der Verbindungsindikator oben rechts
4. Sobald der Punkt grün wird („Verbunden"), siehst du den Desktop des PCs

> **Tipp:** Lege die URL als **Lesezeichen** im Tizen-Browser an, dann ist sie mit einem Klick erreichbar.

---

## Schritt 5 — Drohne verbinden

**Reihenfolge ist wichtig** — erst Server, dann Drohne:

1. Stelle sicher, dass der Relay-Server läuft (Schritt 3) und der Kühlschrank die Seite offen hat.
2. Starte UxPlay/AirServer auf dem PC.
3. iPhone → Kontrollzentrum → **Bildschirmsynchronisierung** → PC auswählen. Auf dem PC sollte das iPhone-Display als Fenster erscheinen.
4. HS Fly App auf dem iPhone starten.
5. Drohne einschalten, mit dem Drohnen-WLAN verbinden (HS Fly App führt dich durch).
6. Das Live-Bild in der HS-Fly-App wird automatisch via AirPlay gespiegelt → auf dem Kühlschrank sichtbar.

---

## Schritt 6 — WLAN-Konflikt umgehen

Die HS360E erzwingt, dass das Steuergerät sich mit ihrem eigenen WLAN-Hotspot verbindet. Dadurch verliert das iPhone das Heimnetz, **und AirPlay funktioniert nicht mehr**.

### Lösungsweg A (empfohlen): zweites Gerät

1. Nutze ein altes **Android-Tablet** oder ein **zweites iPhone** als Drohnen-Controller — dieses Gerät verbindet sich mit dem Drohnen-WLAN.
2. Das Drohnen-Gerät spiegelt per AirPlay/Miracast an den PC.
3. Das Hauptgerät bleibt im Heimnetz und dient nicht als Relay.

### Lösungsweg B: USB-Tethering

Wenn nur ein iPhone verfügbar ist: Verbinde das iPhone per USB-Kabel mit dem PC und nutze **Personal Hotspot (USB)** — dann kann der PC das iPhone-Display via QuickTime empfangen und trotzdem im Heimnetz bleiben. UxPlay/AirServer werden in dem Fall nicht gebraucht; stattdessen teilst du den QuickTime-Screen per Fenster-Capture (benötigt kleine Anpassung, siehe `docs/troubleshooting.md`).

### Lösungsweg C: Mobile Daten parallel

Manche iPhones können AirPlay über Mobilfunk an ein PC im gleichen Apple-Account-Netz schicken. Das ist unzuverlässig und nur als Notbehelf geeignet.

---

## Fertig

Wenn alles funktioniert: Drohne starten, auf dem Kühlschrank verfolgen, Kaffee trinken. 🚁

Für Probleme siehe [troubleshooting.md](troubleshooting.md).
