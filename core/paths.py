# Dream-VoiceTraining — voice analysis for training your speaking voice
# Copyright (C) 2026  Yakuda
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the
# Free Software Foundation, either version 3 of the License, or (at your
# option) any later version.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program.  If not, see <https://www.gnu.org/licenses/>.

"""Ablageorte.

Linux, nach XDG Base Directory Specification:
    Konfiguration   $XDG_CONFIG_HOME/dream-voicetraining/config.json
    Aufnahmen       $XDG_DATA_HOME/dream-voicetraining/sessions/
Fallbacks sind ~/.config und ~/.local/share.

Windows:
    Konfiguration   %APPDATA%\\Dream-VoiceTraining\\config.json
    Aufnahmen       %LOCALAPPDATA%\\Dream-VoiceTraining\\sessions\\

Die Aufnahmen liegen dort bewusst im lokalen Zweig: bei einem
servergespeicherten Profil wanderten sonst hunderte WAV-Dateien bei jeder
An- und Abmeldung durchs Netz.

DREAM_VOICETRAINING_HOME ueberschreibt beides mit einem gemeinsamen Ordner,
praktisch fuer Tests und portable Varianten.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

WINDOWS = sys.platform.startswith("win")
FROZEN = getattr(sys, "frozen", False)
# PyInstaller entpackt die Beigaben in einen temporaeren Ordner.
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", "")) if FROZEN else None

# Der Projektordner: paths.py liegt in core/, alles andere (assets,
# packaging, CHANGELOG.md) eine Ebene darueber.
SOURCE_DIR = Path(__file__).resolve().parents[1]

APP_ID = "dream-voicetraining"
APP_NAME = "Dream-VoiceTraining"
APP_VERSION = "1.2.1"

APP_URL = "https://github.com/yakuda-stack/Dream-VoiceTraining"
ISSUES_URL = APP_URL + "/issues"
DISCORD_URL = "https://discord.gg/ShNKvvZu74"
# Relay (Cloudflare Worker), das "Feedback senden" ins Forum dv-app-feedback
# stellt — siehe core/feedback.py. Kein Geheimnis, der Webhook bleibt dort.
FEEDBACK_URL = "https://dcb-feedback.sroller108.workers.dev"
KOFI_URL = "https://ko-fi.com/yakuda_"

# Der Changelog aus dem Netz. Zwei Zweignamen, weil ein umbenannter
# Hauptzweig sonst still den Knopf leerlaufen liesse; wer nichts erreicht,
# bekommt die mitgelieferte Datei.
RAW_URL = "https://raw.githubusercontent.com/yakuda-stack/Dream-VoiceTraining"
CHANGELOG_URLS = (f"{RAW_URL}/main/CHANGELOG.md",
                  f"{RAW_URL}/master/CHANGELOG.md")
# Die Highlights sind eine eigene, kurze Datei: pro Version nur das, was
# man bemerkt. Aus dem Changelog herausschneiden liesse sich das nicht
# zuverlaessig, dort steht jede Aenderung gleich gewichtet.
HIGHLIGHTS_URLS = (f"{RAW_URL}/main/HIGHLIGHTS.md",
                   f"{RAW_URL}/master/HIGHLIGHTS.md")


def set_process_name(name: str = APP_ID) -> None:
    """Damit im Systemmonitor nicht "python3" steht.

    setproctitle aendert die vollstaendige Kommandozeile. Fehlt das Paket,
    setzt prctl wenigstens den Kurznamen (comm), der auf 15 Zeichen begrenzt
    ist und den die meisten Monitore anzeigen.
    """
    if WINDOWS:
        # Dort traegt die EXE den Namen, im Taskmanager steht er ohnehin.
        return

    try:
        import setproctitle
        setproctitle.setproctitle(name)
        return
    except Exception:
        pass

    try:
        import ctypes
        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        PR_SET_NAME = 15
        libc.prctl(PR_SET_NAME, ctypes.c_char_p(name[:15].encode()), 0, 0, 0)
    except Exception:
        pass


def icon_file() -> Path | None:
    """Programmsymbol suchen, egal ob aus dem Quellordner oder installiert."""
    candidates = []
    if BUNDLE_DIR is not None:
        candidates += [BUNDLE_DIR / f"{APP_ID}.ico",
                       BUNDLE_DIR / f"{APP_ID}.svg"]
    candidates += [
        SOURCE_DIR / "packaging" / f"{APP_ID}.ico",
        SOURCE_DIR / "packaging" / f"{APP_ID}.svg",
        Path(f"/usr/share/icons/hicolor/scalable/apps/{APP_ID}.svg"),
        Path.home() / ".local/share/icons/hicolor/scalable/apps" / f"{APP_ID}.svg",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None

def intro_shot(name: str) -> Path | None:
    """Bildschirmfoto fuer die Einfuehrung suchen.

    Liegt im Quellordner unter assets/intro und wird von den Paketen daneben
    installiert. Wer nur die .py-Dateien kopiert, bekommt None zurueck und
    die Einfuehrung zeigt die Seite ohne Bild — das ist kein Fehlerfall.

    Gesucht wird an mehreren Stellen, weil __file__ nicht immer dorthin
    zeigt, wo die Dateien liegen: ein Startskript kann ein Symlink sein,
    und .resolve() folgt ihm bis ins Ziel.
    """
    for folder in intro_folders():
        candidate = folder / name
        if candidate.is_file():
            return candidate
    debuglog_note(f"intro_shot: {name} nicht gefunden in "
                  + ", ".join(str(f) for f in intro_folders()))
    return None


def intro_folders() -> list[Path]:
    """Alle Orte, an denen die Bilder der Einfuehrung liegen koennen."""
    folders = []
    if BUNDLE_DIR is not None:
        folders.append(BUNDLE_DIR / "assets" / "intro")
    folders.append(SOURCE_DIR / "assets" / "intro")
    # Der Ordner des aufgerufenen Skripts und das Arbeitsverzeichnis: beides
    # trifft zu, wenn jemand das Programm aus seinem Ordner heraus startet,
    # ohne dass __file__ dorthin zeigt.
    try:
        started = Path(sys.argv[0]).resolve().parent
        folders.append(started / "assets" / "intro")
    except (OSError, IndexError):
        pass
    folders.append(Path.cwd() / "assets" / "intro")
    folders.append(Path(f"/usr/share/{APP_ID}/assets/intro"))
    folders.append(Path(f"/usr/lib/{APP_ID}/assets/intro"))

    seen, unique = set(), []
    for folder in folders:
        if folder not in seen:
            seen.add(folder)
            unique.append(folder)
    return unique


def debuglog_note(message: str) -> None:
    """Notiz ins Fehlerprotokoll, ohne dass paths davon abhaengt.

    Der Import steht hier drin und nicht oben: debuglog holt sich paths,
    ein Import auf Modulebene machte daraus einen Ring.
    """
    try:
        from core import debuglog
        debuglog.record_note("paths", message)
    except Exception:
        pass


def _doc_file(name: str) -> Path | None:
    """Eine mitgelieferte Textdatei (CHANGELOG.md, HIGHLIGHTS.md) suchen.

    Liegt im Quellordner, wird von den Paketen unter share/doc abgelegt und
    von PyInstaller neben die EXE entpackt.
    """
    candidates = []
    if BUNDLE_DIR is not None:
        candidates.append(BUNDLE_DIR / name)
    candidates += [
        SOURCE_DIR / name,
        Path(f"/usr/share/doc/{APP_ID}/{name}"),
        Path(f"/usr/share/{APP_ID}/{name}"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def changelog_file() -> Path | None:
    """Die mitgelieferte CHANGELOG.md suchen.

    Der Rueckfall, wenn die Fassung im Netz nicht erreichbar ist. Fehlt sie,
    sagt das Fenster das — ein Programm, das ohne seinen Changelog laeuft,
    ist kein Fehlerfall.
    """
    return _doc_file("CHANGELOG.md")


def highlights_file() -> Path | None:
    """Die mitgelieferte HIGHLIGHTS.md suchen, gleicher Rueckfall."""
    return _doc_file("HIGHLIGHTS.md")


ENV_OVERRIDE = "DREAM_VOICETRAINING_HOME"

# Frueher benutzte Orte, aus denen beim Start uebernommen wird.
LEGACY_APP_IDS = ("voicetfy",)


def _xdg(var: str, default: str) -> Path:
    base = os.environ.get(var)
    return (Path(base) if base else Path.home() / default).expanduser()


def _windows_dir(variable: str, fallback: str) -> Path:
    base = os.environ.get(variable)
    return Path(base) if base else Path.home() / "AppData" / fallback


PORTABLE_MARKER = "portable.txt"


def looks_portable(executable: Path | None = None) -> bool:
    """Ob diese EXE portabel gemeint ist.

    Erkannt an einer Datei "portable.txt" neben der EXE oder daran, dass
    "portable" im Dateinamen steht. Ohne Nebenwirkungen, damit auch die
    Selbstinstallation danach fragen kann, ohne einen Datenordner anzulegen.
    """
    executable = Path(executable or sys.executable).resolve()
    return ((executable.parent / PORTABLE_MARKER).is_file()
            or "portable" in executable.stem.lower())


def _portable_root() -> Path | None:
    """Ordner neben der EXE, wenn portabel gestartet.

    Laesst sich der Ordner nicht beschreiben — schreibgeschuetzter
    Datentraeger, Programme-Verzeichnis —, faellt alles auf die normalen
    Benutzerordner zurueck, statt beim Start zu scheitern.
    """
    if not FROZEN:
        return None

    executable = Path(sys.executable).resolve()
    if not looks_portable(executable):
        return None

    root = executable.parent / f"{APP_NAME}-Data"
    try:
        root.mkdir(parents=True, exist_ok=True)
        probe = root / ".writetest"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
    except OSError:
        return None
    return root


PORTABLE_ROOT = _portable_root()
PORTABLE = PORTABLE_ROOT is not None


def _roots() -> tuple[Path, Path]:
    if PORTABLE_ROOT is not None:
        return PORTABLE_ROOT, PORTABLE_ROOT
    override = os.environ.get(ENV_OVERRIDE)
    if override:
        root = Path(override).expanduser()
        return root, root
    if WINDOWS:
        return (_windows_dir("APPDATA", "Roaming") / APP_NAME,
                _windows_dir("LOCALAPPDATA", "Local") / APP_NAME)
    return (_xdg("XDG_CONFIG_HOME", ".config") / APP_ID,
            _xdg("XDG_DATA_HOME", ".local/share") / APP_ID)


CONFIG_DIR, DATA_DIR = _roots()
SESSION_DIR = DATA_DIR / "sessions"
BACKGROUND_DIR = DATA_DIR / "backgrounds"
CACHE_DIR = DATA_DIR / "cache"
CONFIG_PATH = CONFIG_DIR / "config.json"
SESSION_INDEX = SESSION_DIR / "sessions.json"


def ensure_dirs() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    BACKGROUND_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _adopt_file(source: Path, target: Path, moved: list[str]) -> None:
    if source.is_file() and not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        moved.append(target.name)


def _adopt_dir(source: Path, target: Path, moved: list[str]) -> None:
    if not source.is_dir():
        return
    target.mkdir(parents=True, exist_ok=True)
    for item in sorted(source.iterdir()):
        if item.is_file():
            _adopt_file(item, target / item.name, moved)
    try:
        source.rmdir()
    except OSError:
        pass


def migrate_from(app_dir: Path) -> list[str]:
    """Altbestand einsammeln: neben dem Programm und aus frueheren App-IDs.

    Vorhandene Dateien am Ziel werden nie ueberschrieben.
    """
    moved: list[str] = []
    ensure_dirs()

    # 1) Direkt neben dem Programm (frueheste Variante)
    _adopt_file(app_dir / "config.json", CONFIG_PATH, moved)
    _adopt_dir(app_dir / "sessions", SESSION_DIR, moved)

    # 2) Frueher benutzte App-IDs unter XDG
    for legacy in LEGACY_APP_IDS:
        for base in (_xdg("XDG_CONFIG_HOME", ".config"),
                     _xdg("XDG_DATA_HOME", ".local/share")):
            old = base / legacy
            if not old.is_dir() or old in (CONFIG_DIR, DATA_DIR):
                continue
            _adopt_file(old / "config.json", CONFIG_PATH, moved)
            _adopt_dir(old / "sessions", SESSION_DIR, moved)
            try:
                old.rmdir()
            except OSError:
                pass
    return moved
