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

"""Laufzeit-Einstellungen mit JSON-Persistenz und Vorlagen.

`CFG` ist eine Singleton-Instanz, die von analysis.py zur Laufzeit gelesen
wird. Aenderungen werden per apply() an Ort und Stelle uebernommen, damit
alle Module ohne Neustart die neuen Werte sehen.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from typing import NamedTuple

from core import i18n
from core import naming
from core.paths import CONFIG_PATH

LEGACY_PROFILE_NAME = "My target"


@dataclass
class Settings:
    silence_rms: float = 0.0015
    pitch_floor: float = 60.0
    pitch_ceiling: float = 500.0
    formant_ceiling: float = 5000.0
    zone_low: float = 145.0
    zone_high: float = 185.0
    voicing_threshold: float = 0.65
    min_voiced_ratio: float = 0.15

    def clamped(self) -> "Settings":
        """Grenzen einhalten und widerspruechliche Werte korrigieren."""
        out = Settings(**asdict(self))
        for param in PARAMS:
            value = getattr(out, param.attr)
            setattr(out, param.attr, float(min(max(value, param.lo), param.hi)))
        if out.pitch_ceiling <= out.pitch_floor + 20.0:
            out.pitch_ceiling = out.pitch_floor + 20.0
        if out.zone_high <= out.zone_low + 5.0:
            out.zone_high = out.zone_low + 5.0
        return out


class Param(NamedTuple):
    attr: str
    unit: str
    lo: float
    hi: float
    step: float
    decimals: int

    @property
    def label(self) -> str:
        return i18n.t(f"param_{self.attr}")

    @property
    def hint(self) -> str:
        return i18n.t(f"param_{self.attr}_hint")


PARAMS = [
    Param("silence_rms", "RMS", 0.0002, 0.0500, 0.0005, 4),
    Param("pitch_floor", "Hz", 30.0, 300.0, 5.0, 0),
    Param("pitch_ceiling", "Hz", 120.0, 900.0, 10.0, 0),
    Param("formant_ceiling", "Hz", 3500.0, 7000.0, 100.0, 0),
    Param("zone_low", "Hz", 80.0, 300.0, 5.0, 0),
    Param("zone_high", "Hz", 100.0, 400.0, 5.0, 0),
    Param("voicing_threshold", "", 0.30, 0.95, 0.05, 2),
    Param("min_voiced_ratio", "", 0.00, 0.60, 0.05, 2),
]

# Schluessel, keine Namen: der Name steht uebersetzt in i18n und der
# Schluessel landet in der Konfiguration. Frueher standen hier deutsche
# Namen, die in der englischen Oberflaeche deutsch blieben.
BUILTIN_TEMPLATES: dict[str, Settings] = {
    "standard": Settings(),
    "quiet_mic": Settings(
        silence_rms=0.0006, pitch_floor=60.0, pitch_ceiling=500.0,
        formant_ceiling=5000.0),
    "low_voice": Settings(
        silence_rms=0.0015, pitch_floor=50.0, pitch_ceiling=350.0,
        formant_ceiling=5000.0),
    "high_voice": Settings(
        silence_rms=0.0020, pitch_floor=100.0, pitch_ceiling=600.0,
        formant_ceiling=5500.0),
    "formants": Settings(
        silence_rms=0.0040, pitch_floor=60.0, pitch_ceiling=400.0,
        formant_ceiling=5000.0, voicing_threshold=0.70),
    "noisy": Settings(
        silence_rms=0.0030, pitch_floor=70.0, pitch_ceiling=500.0,
        formant_ceiling=5000.0, voicing_threshold=0.80, min_voiced_ratio=0.25),
}

DEFAULT_TEMPLATE = "standard"

# Was bis 1.0.6 in der Konfiguration stand.
LEGACY_TEMPLATES = {
    "Standard": "standard",
    "Leises Mikrofon": "quiet_mic",
    "Tiefe Stimme / Baseline": "low_voice",
    "Hohe Stimme": "high_voice",
    "Formantmessung (Vokal halten)": "formants",
    "Lautes Umfeld / strenger": "noisy",
}

# Aktive Konfiguration. analysis.py liest hier zur Laufzeit.
CFG = Settings()

_state = {"active_template": DEFAULT_TEMPLATE, "user_templates": {}, "device": None, "language": "en", "profile": "feminin", "live_profile": "none",
          "view": {}, "user_profiles": {}, "theme": {}, "intro_done": False, "install_asked": False,
          "builtin_overrides": {},
          "warn_low_level": True, "recording_type": "reading",
          "fixed_spec_scale": False, "formant_guides": True,
          "session_dir": None, "month_folders": False, "type_in_name": False,
          "naming": None, "name_counter": {"period": "", "value": 0},
          "practice_texts": {}, "practice_choice": "builtin",
          "user_types": {}, "reference_file": None, "break_minutes": 20,
          "update_check": None, "feedback_name": "", "feedback_contacts": []}


def apply(new: Settings) -> None:
    """Werte in die Singleton-Instanz uebernehmen (in place)."""
    valid = new.clamped()
    for f in fields(Settings):
        setattr(CFG, f.name, getattr(valid, f.name))


def snapshot() -> Settings:
    return Settings(**asdict(CFG))


def get_device() -> str | None:
    return _state["device"]


def set_device(key: str | None) -> None:
    if _state["device"] != key:
        _state["device"] = key
        save()


def get_language() -> str:
    return _state["language"]


def set_language(code: str) -> None:
    if _state["language"] != code:
        _state["language"] = code
        save()


def get_profile() -> str:
    """Ziel der Detailansicht und der Auswertung."""
    return _state["profile"]


def get_live_profile() -> str:
    """Ziel der Live-Ansicht.

    Absichtlich getrennt und standardmaessig aus: eine mitlaufende
    Zielanzeige lenkt beim Sprechen ab, und Ablenkung ist beim Training
    das Gegenteil von hilfreich.
    """
    return _state["live_profile"]


def set_live_profile(key: str) -> None:
    if _state["live_profile"] != key:
        _state["live_profile"] = key
        save()


def set_profile(key: str) -> None:
    if _state["profile"] != key:
        _state["profile"] = key
        save()


DEFAULT_VIEW = {
    "columns": None,          # None = Standardauswahl aus columns.py
    "sort": "date",
    "descending": True,
    "period_on": False,
    "period_from": "",
    "period_to": "",
}


def get_user_profiles() -> dict[str, dict]:
    return {name: dict(ranges)
            for name, ranges in _state["user_profiles"].items()}


def get_builtin_overrides() -> dict[str, dict]:
    return {name: dict(ranges)
            for name, ranges in _state["builtin_overrides"].items()}


def save_builtin_override(name: str, ranges: dict) -> None:
    _state["builtin_overrides"][name] = dict(ranges)
    save()


def reset_builtin(name: str) -> bool:
    if name in _state["builtin_overrides"]:
        del _state["builtin_overrides"][name]
        save()
        return True
    return False


def save_user_profile(name: str, ranges: dict) -> None:
    _state["user_profiles"][name] = dict(ranges)
    save()


def delete_user_profile(name: str) -> bool:
    if name in _state["user_profiles"]:
        del _state["user_profiles"][name]
        save()
        return True
    return False


def get_warn_low_level() -> bool:
    return bool(_state["warn_low_level"])


def set_warn_low_level(enabled: bool) -> None:
    _state["warn_low_level"] = bool(enabled)
    save()


def get_fixed_spec_scale() -> bool:
    """Feste dB-Farbskala im Spektrogramm der Detailansicht.

    Aus ist die Voreinstellung: eine einzelne Aufnahme anzusehen ist der
    haeufigere Fall, und dafuer ist die mitrechnende Aussteuerung besser —
    eine leise Aufnahme waere sonst durchgehend schwarz. Wer zwei
    Aufnahmen nebeneinander legt, schaltet um.
    """
    return bool(_state["fixed_spec_scale"])


def set_fixed_spec_scale(enabled: bool) -> None:
    if _state["fixed_spec_scale"] != bool(enabled):
        _state["fixed_spec_scale"] = bool(enabled)
        save()


def get_formant_guides() -> bool:
    """Waagerechte Orientierungslinien fuer F1/F2/F3 im Spektrogramm.

    An als Voreinstellung: ohne einen Anhaltspunkt an der Frequenzachse
    ist ein Spektrogramm fuer die meisten ein huebsches Muster, und die
    Linien lassen sich schneller abschalten als vermissen.
    """
    return bool(_state["formant_guides"])


def set_formant_guides(enabled: bool) -> None:
    if _state["formant_guides"] != bool(enabled):
        _state["formant_guides"] = bool(enabled)
        save()


def get_reference_file() -> str | None:
    """Aufnahme, die als Vorbild vor dem Ueben abgespielt wird.

    Gespeichert ist der Name relativ zum Aufnahmeordner, wie in der
    Sessionliste.
    """
    return _state["reference_file"]


def set_reference_file(name: str | None) -> None:
    if _state["reference_file"] != name:
        _state["reference_file"] = name
        save()


BREAK_MAX = 120


def get_update_check() -> bool | None:
    """Beim Start bei GitHub nach einer neueren Version fragen.

    None heisst: noch nicht gefragt. Dann fragt das Programm einmal nach,
    statt ungefragt ins Netz zu gehen — auch bei allen, die von einer
    aelteren Version ohne diese Pruefung kommen.
    """
    value = _state["update_check"]
    return None if value is None else bool(value)


def set_update_check(enabled: bool) -> None:
    if _state["update_check"] != bool(enabled):
        _state["update_check"] = bool(enabled)
        save()


def get_feedback_name() -> str:
    """Name aus dem letzten Feedback-Bericht, fuer den naechsten."""
    return str(_state["feedback_name"] or "")


def set_feedback_name(name: str) -> None:
    if _state["feedback_name"] != name:
        _state["feedback_name"] = str(name)
        save()


def get_feedback_contacts() -> list[dict]:
    """Kontaktwege aus dem letzten Feedback-Bericht: [{type, value}, ...]."""
    return [dict(c) for c in _state["feedback_contacts"]]


def set_feedback_contacts(contacts: list[dict]) -> None:
    if _state["feedback_contacts"] != contacts:
        _state["feedback_contacts"] = [dict(c) for c in contacts]
        save()


def get_break_minutes() -> int:
    """Nach so vielen Minuten Dauerlauf erinnert das Programm an eine Pause.

    0 schaltet die Erinnerung ab.
    """
    return int(_state["break_minutes"])


def set_break_minutes(minutes: int) -> None:
    value = max(0, min(BREAK_MAX, int(minutes)))
    if _state["break_minutes"] != value:
        _state["break_minutes"] = value
        save()


def get_recording_type() -> str:
    return _state["recording_type"]


def set_recording_type(key: str) -> None:
    if _state["recording_type"] != key:
        _state["recording_type"] = key
        save()


def get_session_dir() -> str | None:
    """Selbst gewaehlter Aufnahmeordner, None fuer den Standardort."""
    return _state["session_dir"]


def set_session_dir(folder: str | None) -> None:
    value = str(folder) if folder else None
    if _state["session_dir"] != value:
        _state["session_dir"] = value
        save()


def get_month_folders() -> bool:
    return bool(_state["month_folders"])


def set_month_folders(enabled: bool) -> None:
    if _state["month_folders"] != bool(enabled):
        _state["month_folders"] = bool(enabled)
        save()


def get_type_in_name() -> bool:
    return bool(_state["type_in_name"])


def set_type_in_name(enabled: bool) -> None:
    if _state["type_in_name"] != bool(enabled):
        _state["type_in_name"] = bool(enabled)
        save()


# --------------------------------------------------------- Namensschema

def get_naming() -> dict:
    """Das eingestellte Namensschema, immer vollstaendig und gueltig.

    Steht noch keines in der Konfiguration, wird es aus den beiden alten
    Schaltern gebaut. Das passiert hier und nicht in load(), damit auch
    eine Konfiguration ohne Schema — etwa aus einer aelteren Fassung, die
    zwischendurch lief — dasselbe Ergebnis liefert.
    """
    stored = _state["naming"]
    if not isinstance(stored, dict):
        return naming.from_legacy(_state["month_folders"],
                                  _state["type_in_name"])
    return naming.normalize(stored)


def set_naming(scheme: dict) -> None:
    clean = naming.normalize(scheme)
    if _state["naming"] != clean:
        _state["naming"] = clean
        save()


def get_name_counter() -> dict:
    raw = _state["name_counter"]
    raw = raw if isinstance(raw, dict) else {}
    try:
        value = int(raw.get("value", 0))
    except (TypeError, ValueError):
        value = 0
    return {"period": str(raw.get("period", "")), "value": max(value, 0)}


def set_name_counter(period: str, value: int) -> None:
    _state["name_counter"] = {"period": str(period), "value": int(value)}
    save()


# ------------------------------------------------------ Aufnahmetypen

def get_user_types() -> dict[str, str]:
    """Eigene Aufnahmetypen: Kuerzel -> Name."""
    return {code: str(name) for code, name in _state["user_types"].items()}


def save_user_type(code: str, name: str) -> None:
    _state["user_types"][str(code)] = str(name)
    save()


def delete_user_type(code: str) -> bool:
    if code in _state["user_types"]:
        del _state["user_types"][code]
        save()
        return True
    return False


# --------------------------------------------------------- Uebungstexte

def get_practice_texts() -> dict[str, str]:
    return {name: str(text) for name, text in _state["practice_texts"].items()}


def save_practice_text(name: str, text: str) -> None:
    _state["practice_texts"][str(name)] = str(text)
    save()


def delete_practice_text(name: str) -> bool:
    if name in _state["practice_texts"]:
        del _state["practice_texts"][name]
        save()
        return True
    return False


def get_practice_choice() -> str:
    return str(_state["practice_choice"])


def set_practice_choice(key: str) -> None:
    if _state["practice_choice"] != key:
        _state["practice_choice"] = str(key)
        save()


def get_intro_done() -> bool:
    return bool(_state["intro_done"])


def get_install_asked() -> bool:
    """Ob die Windows-Frage nach Umzug und Verknuepfung schon gestellt war.

    Eine Frage, die bei jedem Start wiederkommt, ist eine Zumutung — auch
    ein Nein wird hier vermerkt.
    """
    return bool(_state["install_asked"])


def set_install_asked(asked: bool) -> None:
    _state["install_asked"] = bool(asked)


def set_intro_done(done: bool) -> None:
    if _state["intro_done"] != bool(done):
        _state["intro_done"] = bool(done)
        save()


def get_theme() -> dict:
    return dict(_state["theme"])


def set_theme(data: dict) -> None:
    _state["theme"] = dict(data)
    save()


def get_view() -> dict:
    return {**DEFAULT_VIEW, **_state["view"]}


def set_view(view: dict) -> None:
    _state["view"] = {k: v for k, v in view.items() if k in DEFAULT_VIEW}
    save()


def all_templates() -> dict[str, Settings]:
    merged = dict(BUILTIN_TEMPLATES)
    merged.update(_state["user_templates"])
    return merged


def is_builtin(name: str) -> bool:
    return name in BUILTIN_TEMPLATES


def template_label(name: str) -> str:
    """Anzeigename einer Vorlage.

    Eingebaute Vorlagen tragen einen Schluessel und werden uebersetzt,
    eigene heissen so, wie der Benutzer sie genannt hat.
    """
    if name in BUILTIN_TEMPLATES:
        return i18n.t(f"tpl_{name}")
    return name


def active_template() -> str:
    return _state["active_template"]


def set_active_template(name: str) -> None:
    _state["active_template"] = name


def save_template(name: str, values: Settings) -> None:
    _state["user_templates"][name] = values.clamped()
    _state["active_template"] = name
    save()


def delete_template(name: str) -> bool:
    if name in _state["user_templates"]:
        del _state["user_templates"][name]
        if _state["active_template"] == name:
            _state["active_template"] = DEFAULT_TEMPLATE
        save()
        return True
    return False


def load() -> None:
    if not CONFIG_PATH.exists():
        return
    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return

    known = {f.name for f in fields(Settings)}
    values = {k: float(v) for k, v in raw.get("values", {}).items() if k in known}
    if values:
        apply(Settings(**{**asdict(Settings()), **values}))

    templates = {}
    for name, data in raw.get("user_templates", {}).items():
        clean = {k: float(v) for k, v in data.items() if k in known}
        templates[name] = Settings(**{**asdict(Settings()), **clean}).clamped()
    _state["user_templates"] = templates
    active = raw.get("active_template", DEFAULT_TEMPLATE)
    _state["active_template"] = LEGACY_TEMPLATES.get(active, active)
    _state["device"] = raw.get("device")
    _state["language"] = raw.get("language", "en")
    _state["profile"] = raw.get("profile", "feminin")
    _state["live_profile"] = raw.get("live_profile", "none")
    stored = raw.get("view")
    _state["view"] = stored if isinstance(stored, dict) else {}
    _state["intro_done"] = bool(raw.get("intro_done", False))
    _state["install_asked"] = bool(raw.get("install_asked", False))
    theme = raw.get("theme")
    _state["theme"] = theme if isinstance(theme, dict) else {}
    profiles = raw.get("user_profiles")
    _state["user_profiles"] = profiles if isinstance(profiles, dict) else {}
    overrides = raw.get("builtin_overrides")
    _state["builtin_overrides"] = overrides if isinstance(overrides, dict) else {}
    # Uebernahme aus der Fassung mit nur einem festen Ziel.
    legacy = raw.get("custom_target")
    if isinstance(legacy, dict) and legacy and not _state["user_profiles"]:
        _state["user_profiles"] = {LEGACY_PROFILE_NAME: legacy}
        if _state.get("profile") == "custom":
            _state["profile"] = "user:" + LEGACY_PROFILE_NAME
    _state["warn_low_level"] = bool(raw.get("warn_low_level", True))
    _state["fixed_spec_scale"] = bool(raw.get("fixed_spec_scale", False))
    _state["formant_guides"] = bool(raw.get("formant_guides", True))
    _state["recording_type"] = raw.get("recording_type", "reading")
    folder = raw.get("session_dir")
    _state["session_dir"] = str(folder) if folder else None
    _state["month_folders"] = bool(raw.get("month_folders", False))
    _state["type_in_name"] = bool(raw.get("type_in_name", False))
    # Fehlt das Schema, bleibt hier None: get_naming() baut es dann aus den
    # beiden Schaltern darueber. Geschrieben wird es erst, wenn jemand die
    # Optionen bearbeitet — eine Konfiguration ungefragt umzuschreiben, nur
    # weil das Programm einmal startete, waere unfreundlich gegenueber dem,
    # der noch die alte Fassung danebenliegen hat.
    scheme = raw.get("naming")
    _state["naming"] = naming.normalize(scheme) if isinstance(scheme, dict) else None
    counter = raw.get("name_counter")
    _state["name_counter"] = (counter if isinstance(counter, dict)
                              else {"period": "", "value": 0})
    texts = raw.get("practice_texts")
    _state["practice_texts"] = ({str(k): str(v) for k, v in texts.items()}
                                if isinstance(texts, dict) else {})
    _state["practice_choice"] = str(raw.get("practice_choice", "builtin"))
    kinds = raw.get("user_types")
    _state["user_types"] = ({str(k): str(v) for k, v in kinds.items()}
                            if isinstance(kinds, dict) else {})
    reference = raw.get("reference_file")
    _state["reference_file"] = str(reference) if reference else None
    try:
        minutes = int(raw.get("break_minutes", 20))
    except (TypeError, ValueError):
        minutes = 20
    _state["break_minutes"] = max(0, min(BREAK_MAX, minutes))
    stored = raw.get("update_check")
    _state["update_check"] = None if stored is None else bool(stored)
    _state["feedback_name"] = str(raw.get("feedback_name") or "")
    contacts = raw.get("feedback_contacts")
    _state["feedback_contacts"] = ([c for c in contacts if isinstance(c, dict)]
                                   if isinstance(contacts, list) else [])
    i18n.set_language(_state["language"])


def save() -> None:
    payload = {
        "active_template": _state["active_template"],
        "device": _state["device"],
        "language": _state["language"],
        "profile": _state["profile"],
        "live_profile": _state["live_profile"],
        "view": _state["view"],
        "user_profiles": _state["user_profiles"],
        "theme": _state["theme"],
        "intro_done": _state["intro_done"],
        "install_asked": _state["install_asked"],
        "builtin_overrides": _state["builtin_overrides"],
        "warn_low_level": _state["warn_low_level"],
        "fixed_spec_scale": _state["fixed_spec_scale"],
        "formant_guides": _state["formant_guides"],
        "recording_type": _state["recording_type"],
        "session_dir": _state["session_dir"],
        "month_folders": _state["month_folders"],
        "type_in_name": _state["type_in_name"],
        "naming": _state["naming"],
        "name_counter": _state["name_counter"],
        "practice_texts": _state["practice_texts"],
        "practice_choice": _state["practice_choice"],
        "user_types": _state["user_types"],
        "reference_file": _state["reference_file"],
        "break_minutes": _state["break_minutes"],
        "update_check": _state["update_check"],
        "feedback_name": _state["feedback_name"],
        "feedback_contacts": _state["feedback_contacts"],
        "values": asdict(CFG),
        "user_templates": {n: asdict(s) for n, s in _state["user_templates"].items()},
    }
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(CONFIG_PATH)
