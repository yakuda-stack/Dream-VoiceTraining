"""Feedback an den Discord-Server: Pruefen, Payload, Senden (ohne Netz)."""

import io
import json
import urllib.error

import pytest

from core import feedback
from core import i18n
from core import paths


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_check_keys_exist_in_locales():
    for key in ("feedback_err_kind", "feedback_err_title", "feedback_err_text",
                "feedback_err_offline", "feedback_err_too_many",
                "feedback_need_logs", "feedback_need_consent"):
        assert i18n.t(key) != key


def test_check():
    assert feedback.check("nope", "Title", "long enough text") == "feedback_err_kind"
    assert feedback.check("bug", "ab", "long enough text") == "feedback_err_title"
    assert feedback.check("bug", "Title", "short") == "feedback_err_text"
    assert feedback.check("wish", "Title", "long enough text") == ""
    assert feedback.BUG_KINDS == {"bug"}


def test_payload_and_contacts():
    raw = [("Discord", " me "), ("E-Mail", ""), ("Myspace", "x"),
           ("VRChat", "a"), ("Fluxer", "b"), ("Other", "c"), ("Discord", "d")]
    p = feedback.build_payload("bug", "Title", "x" * 5000, name="n" * 99,
                               contacts=raw, logs="L" * 99_999,
                               sysinfo=feedback.system_info())
    assert p["consent"] is True
    assert len(p["text"]) == feedback.MAX_TEXT
    assert len(p["name"]) == feedback.MAX_NAME
    assert len(p["contacts"]) == feedback.MAX_CONTACTS
    assert p["contacts"][1] == {"type": "Other", "value": "x"}
    assert len(p["logs"]) == feedback.MAX_LOGS
    assert p["sysinfo"]["App"] == paths.APP_VERSION


def test_logs_are_anonymized():
    from pathlib import Path
    home = str(Path.home())
    assert home not in feedback.anonymize(f"open {home}/x")
    assert isinstance(feedback.collect_logs(), str)


def test_send_posts_with_app_header(monkeypatch):
    seen = {}

    def fake(req, timeout):
        seen["req"] = req
        return _Resp(b'{"ok": true}')
    monkeypatch.setattr(feedback.urllib.request, "urlopen", fake)
    assert feedback.send({"kind": "bug"}, url="https://x.invalid") is True
    assert seen["req"].get_header("X-dcb-app") == "dream-voicetraining"
    assert json.loads(seen["req"].data) == {"kind": "bug"}


@pytest.mark.parametrize("code,key", [(429, "feedback_err_too_many"),
                                      (500, "feedback_err_other")])
def test_send_http_errors(monkeypatch, code, key):
    def fake(req, timeout):
        raise urllib.error.HTTPError(req.full_url, code, "x", {}, None)
    monkeypatch.setattr(feedback.urllib.request, "urlopen", fake)
    with pytest.raises(feedback.FeedbackError) as e:
        feedback.send({}, url="https://x.invalid")
    assert e.value.code == key


def test_send_offline(monkeypatch):
    def fake(req, timeout):
        raise urllib.error.URLError("down")
    monkeypatch.setattr(feedback.urllib.request, "urlopen", fake)
    with pytest.raises(feedback.FeedbackError) as e:
        feedback.send({}, url="https://x.invalid")
    assert e.value.code == "feedback_err_offline"
