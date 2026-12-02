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

"""Feedback, Wuensche und Fehlerberichte an den Discord-Server, ohne Qt.

Einstellungen → Info → "Feedback senden" landet hier. Der Bericht geht an
ein kleines Relay (Cloudflare Worker, paths.FEEDBACK_URL), das ihn als
neuen Beitrag ins Forum dv-app-feedback stellt. Dasselbe Relay bedient
OSC-DreamChatbox; welches Programm schreibt, steht im Header APP_HEADER.

Warum ein Relay und nicht Discord direkt: eine Webhook-Adresse im
Programm koennte jeder auslesen und den Kanal zuspammen. Das Relay haelt
sie geheim, prueft Laengen, begrenzt Berichte pro Stunde und gibt die
IP-Adresse nicht weiter.

Gesendet wird nur mit Zustimmung. Systeminfo und Protokoll (das
Debug-Protokoll aus core/debuglog.py, als logs.txt) braucht ein
Fehlerbericht, bei allem anderen sind sie freiwillig. Vor dem Senden
werden Home-Ordner und Benutzername unkenntlich gemacht.
"""

from __future__ import annotations

import getpass
import json
import os
import platform
import re
import urllib.error
import urllib.request
from pathlib import Path

from core import debuglog
from core import paths

#: Arten, die man auswaehlen kann (Text kommt aus den Sprachdateien:
#: feedback_kind_<key>)
KINDS = ("wish", "feedback", "bug", "other")
#: nur ein Fehlerbericht braucht Systeminfo und Protokoll
BUG_KINDS = {"bug"}

MAX_NAME = 40
MAX_TITLE = 100
MAX_TEXT = 2000
MIN_TITLE = 3
MIN_TEXT = 10
MAX_CONTACT = 100
MAX_CONTACTS = 5
MAX_LOGS = 60_000

#: Wege, ueber die man zurueckgefragt werden kann — gleiche Liste wie im Relay
CONTACT_TYPES = ("Discord", "E-Mail", "Fluxer", "VRChat", "Other")

TIMEOUT = 15
#: Kein Geheimnis (steht ja hier) — haelt nur Crawler und Bots vom Relay fern
APP_HEADER = ("x-dcb-app", "dream-voicetraining")


class FeedbackError(Exception):
    """Bericht kam nicht an. ``code`` ist ein Sprachschluessel."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


# --------------------------------------------------------------- Systeminfo

def _distro() -> str:
    try:
        info = platform.freedesktop_os_release()
    except (OSError, AttributeError):
        return ""
    return info.get("PRETTY_NAME") or info.get("NAME") or ""


def install_kind() -> str:
    """Wie das Programm installiert ist — beantwortet die erste Rueckfrage."""
    if os.environ.get("APPIMAGE"):
        return "AppImage"
    if paths.FROZEN:
        return "Windows build" if paths.WINDOWS else "frozen"
    if not paths.WINDOWS and str(paths.SOURCE_DIR).startswith("/usr/"):
        return "AUR / system package"
    return "source"


def system_info() -> dict[str, str]:
    if paths.WINDOWS:
        os_line = f"Windows {platform.release()} ({platform.version()})"
    else:
        os_line = f"{_distro() or 'Linux'} (kernel {platform.release()})"
    return {
        "App": paths.APP_VERSION,
        "OS": os_line,
        "Install": install_kind(),
        "Python": platform.python_version(),
    }


# -------------------------------------------------------------- Protokoll

def anonymize(text: str) -> str:
    """Home-Ordner -> ~, Benutzername -> <user>."""
    home = str(Path.home())
    if home and home not in ("/", "\\"):
        text = text.replace(home, "~").replace(home.replace("\\", "/"), "~")
    try:
        user = getpass.getuser()
    except Exception:
        user = os.environ.get("USER") or os.environ.get("USERNAME") or ""
    if len(user) >= 3:
        text = re.sub(rf"(?<![\w]){re.escape(user)}(?![\w])", "<user>",
                      text, flags=re.IGNORECASE)
    return text


def collect_logs() -> str:
    """Das Debug-Protokoll, wie es auch das Debug-Fenster exportiert —
    nur anonymisiert und auf MAX_LOGS gekuerzt (das Ende bleibt)."""
    text = anonymize(debuglog.as_text())
    raw = text.encode("utf-8")
    if len(raw) > MAX_LOGS:
        text = ("[... cut, only the end is attached ...]\n"
                + raw[-MAX_LOGS:].decode("utf-8", errors="ignore"))
    return text


# ---------------------------------------------------------------- Pruefen

def check(kind: str, title: str, text: str) -> str:
    """Leer, wenn gesendet werden kann, sonst ein Sprachschluessel."""
    if kind not in KINDS:
        return "feedback_err_kind"
    if len(title.strip()) < MIN_TITLE:
        return "feedback_err_title"
    if len(text.strip()) < MIN_TEXT:
        return "feedback_err_text"
    return ""


def clean_contacts(contacts) -> list[dict[str, str]]:
    out = []
    for kind, value in contacts or ():
        value = str(value or "").strip()[:MAX_CONTACT]
        if not value:
            continue
        kind = kind if kind in CONTACT_TYPES else "Other"
        out.append({"type": kind, "value": value})
        if len(out) >= MAX_CONTACTS:
            break
    return out


def build_payload(kind, title, text, name="", sysinfo=None, contacts=None,
                  logs="") -> dict:
    """Der JSON-Koerper fuers Relay. ``consent`` ist immer True: der Dialog
    ruft das erst auf, wenn der Haken gesetzt ist."""
    payload = {
        "kind": kind,
        "title": title.strip()[:MAX_TITLE],
        "text": text.strip()[:MAX_TEXT],
        "name": name.strip()[:MAX_NAME],
        "consent": True,
    }
    if sysinfo:
        payload["sysinfo"] = dict(sysinfo)
    contacts = clean_contacts(contacts)
    if contacts:
        payload["contacts"] = contacts
    if logs:
        payload["logs"] = logs[-MAX_LOGS:]
    return payload


# ---------------------------------------------------------------- Senden

_ERRORS = {
    400: "feedback_err_rejected",
    403: "feedback_err_forbidden",
    429: "feedback_err_too_many",
    502: "feedback_err_discord",
}


def send(payload: dict, url: str = paths.FEEDBACK_URL,
         timeout: int = TIMEOUT) -> bool:
    """POST an das Relay. True oder FeedbackError mit Sprachschluessel."""
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "User-Agent": f"{paths.APP_NAME}/{paths.APP_VERSION}",
                 APP_HEADER[0]: APP_HEADER[1]})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            answer = json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        raise FeedbackError(_ERRORS.get(e.code, "feedback_err_other")) from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise FeedbackError("feedback_err_offline") from e
    except ValueError as e:
        raise FeedbackError("feedback_err_other") from e
    if not answer.get("ok"):
        raise FeedbackError("feedback_err_other")
    return True
