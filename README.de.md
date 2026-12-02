<div align="center">

<img src="packaging/dream-voicetraining.svg" width="110" alt="Dream-VoiceTraining Logo">

# Dream-VoiceTraining

**Messen, was deine Stimme tatsächlich tut — und über Monate verfolgen, wie sie sich verändert.**

Tonhöhe, Resonanz, Schwere und Stimmqualität — Live-Analyse beim Sprechen und dokumentiert über Sessions hinweg.

[![Lizenz: GPL v3](https://img.shields.io/badge/Lizenz-GPLv3-blue.svg)](LICENSE)
[![Drittanbieter-Lizenzen](https://img.shields.io/badge/Drittanbieter-Hinweise-informational)](THIRD_PARTY_NOTICES.md)
![Plattform: Linux | Windows](https://img.shields.io/badge/Plattform-Linux%20%7C%20Windows-informational)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)

[English Version](README.md)

</div>

---
> [!NOTE]
> **Projektstatus: im Grunde fertig.** Alle Kernfunktionen sind umgesetzt und laufen. Es gibt weiterhin Bugfixes und Pflege — Feature-Wünsche gerne über [GitHub Issues](https://github.com/yakuda-stack/Dream-VoiceTraining/issues) oder [Discord](https://discord.gg/ShNKvvZu74).

## ⚡ Schnellstart & Download

Volle Unterstützung für **Linux** und **Windows**. Portable Versionen benötigen keine Installation.

| Plattform | Schnellzugriff / Befehl | Hinweis |
| :--- | :--- | :--- |
| **Linux (Einzeiler)** | `curl -fsSL https://raw.githubusercontent.com/yakuda-stack/Dream-VoiceTraining/main/install.sh \| bash` | Automatische Installation für Arch, Ubuntu, Debian, Fedora, openSUSE |
| **Arch / CachyOS (AUR)** | `paru -S dream-voicetraining` | Offizielles AUR-Paket |
| **Linux (AppImage)** | [AppImage herunterladen](https://github.com/yakuda-stack/Dream-VoiceTraining/releases/download/v1.2.1/Dream-VoiceTraining-1.2.1-x86_64.AppImage) | Einzelne Datei, direkt ausführbar (`chmod +x`) |
| **Windows (Installer)** | [Setup `.exe` herunterladen](https://github.com/yakuda-stack/Dream-VoiceTraining/releases/download/v1.2.1/Dream-VoiceTraining-1.2.1.exe) | Richtet sich beim ersten Start selbst ein: Startmenü- und Desktop-Verknüpfung, ohne Administratorrechte, Deinstallation über Apps & Features |
| **Windows (Portable)** | [Portable `.exe` herunterladen](https://github.com/yakuda-stack/Dream-VoiceTraining/releases/download/v1.2.1/Dream-VoiceTraining-1.2.1-Portable.exe) | Ohne Installation, speichert Daten im eigenen Ordner |
| **Alle Versionen** | [GitHub Releases-Übersicht](https://github.com/yakuda-stack/Dream-VoiceTraining/releases) | Übersicht aller Versionen & Veröffentlichungsnotizen |

---

## 📸 Benutzeroberfläche im Überblick

| Live-Analyse | Session-Verwaltung | Detail-Auswertung |
| :---: | :---: | :---: |
| <img src="assets/dashboard.png" width="280" alt="Live-Ansicht"/> | <img src="assets/sessions.png" width="280" alt="Sessionliste"/> | <img src="assets/details.png" width="280" alt="Detailansicht"/> |
| Echtzeit-Tonhöhe, Formanten (F1/F2) & Stimmgewicht | Verfolge Aufnahmen über Zeit in 25 sortier- und exportierbaren Spalten | 18 akustische Kennwerte & Spektrogramm-Detailansicht |

---

## 🚀 Hauptfunktionen

- **Echtzeit-Stimmanalyse:** Live-Spektrogramm mit Formanten-Tracking (F1/F2), Tonhöhenverlauf, Zonenanzeige und Stimmgewicht (H1–H2).
- **Vorhandene Aufnahmen importieren:** Hol WAV-Dateien von überall auf der Platte herein — 8, 16, 24 oder 32 Bit, mono oder stereo — und werte sie neben deinen Live-Sessions aus. Die Dateien werden kopiert, nicht verschoben.
- **Session-Verwaltung:** Speichert Takes als WAV + JSON. Sortiere, filtere und exportiere eine Tabelle mit 25 Spalten — 18 akustische Kennwerte, der Anteil im Ziel plus Datum, Name, Typ und Datei.
- **Ausschnitts-Modus & Spektrogramm:** Wähle Vokale (z. B. `/a/`, `/i/`, `/u/`) aus und analysiere sie im Detailfenster inklusive Spektrogramm-Ansicht.
- **Eigene Übungstexte & Aufnahmetypen:** Leg eigene Übungstexte an und speichere sie, und definiere Aufnahmetypen über die eingebauten hinaus — damit jede Session dasselbe Material auf dieselbe Weise misst.
- **Fortschritt über die Zeit:** Jeder Kennwert über alle Aufnahmen als Kurve, mit gleitendem Schnitt und dem Bereich einer wählbaren Zielstimme als Band.
- **Anteil im Ziel:** Wie viel einer Aufnahme (und live der letzten 30 Sekunden) im Tonhöhen-Zielbereich lag.
- **Aufnahmen vergleichen:** Zwei bis vier Aufnahmen nebeneinander — jeder Kennwert mit Veränderung von der ältesten zur neuesten, alle abspielbar.
- **Referenz-Aufnahme:** Eine gelungene Aufnahme als Referenz markieren und in der Live-Ansicht direkt vor dem Üben anhören.
- **Serie & Pausen-Erinnerung:** Tage am Stück mit Aufnahme und ein Hinweis auf eine Pause nach 20 Minuten (einstellbar).
- **Anpassbare Zielprofile:** Vergleiche deine Werte mit Zielbereichen für maskuline, androgyne oder feminine Stimmlagen.
- **Update-Hinweis:** Die Versionsnummer unten rechts leuchtet gelb, wenn es ein neues Release gibt — ein Klick zeigt, was neu ist, und den passenden Download.
- **Feedback senden:** *Einstellungen → Info → Feedback senden* — Wunsch, Feedback, Fehler oder Sonstiges, direkt an den Discord des Entwicklers. Name freiwillig, bis zu 5 Kontaktwege; kein GitHub-Konto und kein Server-Beitritt nötig.
- **Datenschutzfreundlich:** Nach XDG-Standards, keine Telemetrie, kein Cloud-Zwang. Netzwerkanfragen nur für die Update-Prüfung, wenn du sie erlaubst (einmal gefragt), für den Changelog und wenn du Feedback sendest (nur was du eingetippt und angehakt hast; Systeminfo und Debug-Protokoll nur mit Zustimmung, Home-Ordner und Benutzername unkenntlich, Aufnahmen nie).

**Sprachen:** Englisch und Deutsch sind eingebaut. Jede Datei im Ordner [`locales/`](locales) erscheint im Sprach-Dropdown — `en.json` kopieren, oben `"lang"` und `"name"` setzen und übersetzen. Fehlende Texte fallen auf Englisch zurück. Eigene Dateien können auch nach `~/.config/dream-voicetraining/locales/`.

*(Du willst wissen, was die Zahlen bedeuten und wie sie zustande kommen? Siehe [Akustik & Methodik](docs/metrics.de.md).)*

---

## ⚠️ Wichtiger Hinweis

> **Dream-VoiceTraining ist ein Messgerät, kein Therapieprogramm oder Medizinprodukt.**

1. **Niemals gegen Schmerz trainieren:** Bei Kratzen, Druckgefühl oder Heiserkeit sofort abbrechen.
2. **Messwerte sind keine Schulnoten:** Stimmwahrnehmung hängt von vielen Faktoren ab, die über reine Akustikwerte hinausgehen.
3. **Logopädie schlägt jede Software:** Eine professionelle Anleitung spart hunderte Stunden Ausprobieren.

---

<details>
<summary><b>🛠️ Selbst Bauen & Entwickler-Installation</b></summary>

### Linux (Quellcode)
System-Abhängigkeit `portaudio` wird benötigt:
```bash
# Systempakete installieren
sudo pacman -S portaudio                        # Arch / CachyOS
sudo apt install libportaudio2 libpulse0        # Debian / Ubuntu / Mint

# Bauen & Starten
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python main.py
```

### Windows (PowerShell Build)
```powershell
powershell -ExecutionPolicy Bypass -File packaging\windows\build_windows.ps1
```
Erzeugt Installer und portable EXE im Ordner `dist/`.

</details>

<details>
<summary><b>📂 Speicherorte & Datenstruktur</b></summary>

Standardpfade des Betriebssystems:
* **Linux:** `~/.config/dream-voicetraining/` (Einstellungen) und `~/.local/share/dream-voicetraining/sessions/` (Aufnahmen).
* **Windows:** `%APPDATA%\Dream-VoiceTraining\` (Einstellungen) und `%LOCALAPPDATA%\Dream-VoiceTraining\` (Aufnahmen).

Eigene Dateinamen-Schemata und Zielordner lassen sich unter **Einstellungen → Optionen** konfigurieren.

</details>

---


### Entwicklungsansatz
KI-Werkzeuge wurden intensiv genutzt, um die Entwicklung und Code-Generierung zu beschleunigen. Systemarchitektur, Feature-Entscheidungen, Code-Reviews und Qualitätskontrolle lagen direkt beim Entwickler. Der gesamte Code wird vor Veröffentlichung ausgeführt und getestet.

---

## 💬 Community & Support

* **Discord:** [Community-Server beitreten](https://discord.gg/ShNKvvZu74)
* **Ko-fi:** [Projekt auf Ko-fi unterstützen](https://ko-fi.com/yakuda_) *(Freiwillig — die Software ist und bleibt kostenlos)*
* **Neuigkeiten:** [Changelog](CHANGELOG.md) | [Highlights](HIGHLIGHTS.md) *(auf Englisch)*
* **Lizenz:** [GPL v3](LICENSE) | [Drittanbieter-Hinweise](THIRD_PARTY_NOTICES.md)

---

<p align="center"><sub>🤖 <b>Transparency note:</b> This project and its documentation are developed with the support of AI coding assistants (<b>Claude by Anthropic</b>). <b>Idea, architecture &amp; UX/UI design:</b> by me. The controls code comes from Yakuda Connect.</sub></p>
<p align="center"><sub>Licensed under GPL-3.0</sub></p>