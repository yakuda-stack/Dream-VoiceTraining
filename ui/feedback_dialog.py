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

"""Fenster "Feedback senden" (Einstellungen → Info).

Art (Wunsch / Feedback / Fehler / Sonstiges), Name (freiwillig), Titel,
Text und bis zu fuenf freiwillige Kontaktwege, damit zurueckgefragt
werden kann. Unten zwei Haken: Systeminfo + Protokoll (bei einem
Fehlerbericht Pflicht, sonst freiwillig) und die Zustimmung (immer
Pflicht). "› Was gesendet wird" zeigt vorher genau, was mitgeht.

Senden bleibt klickbar: fehlt etwas, steht es ueber den Knoepfen, das
Fenster scrollt hin und rahmt den fehlenden Haken ein. Gesendet wird in
einem Daemon-Faden (wie die Update-Pruefung), das Fenster friert nicht
ein. Klappt es nicht, bleibt alles Eingetippte stehen. Name und
Kontakte merkt sich das Programm fuer den naechsten Bericht.
"""

from __future__ import annotations

import threading

from PySide6 import QtCore, QtWidgets

from core import feedback
from core import i18n
from core import settings
from ui.theming import COLORS as NORD

_CONTACT_HINTS = {
    "Discord": "feedback_contact_hint_discord",
    "E-Mail": "feedback_contact_hint_mail",
    "Fluxer": "feedback_contact_hint_fluxer",
    "VRChat": "feedback_contact_hint_vrchat",
    "Other": "feedback_contact_hint_other",
}


class _Sender(QtCore.QObject):
    """Schickt im Hintergrund und meldet sich per Signal im GUI-Faden."""

    done = QtCore.Signal()
    failed = QtCore.Signal(str)

    def start(self, args: dict, with_logs: bool) -> None:
        threading.Thread(target=self._run, args=(args, with_logs),
                         name="feedback-send", daemon=True).start()

    def _run(self, args: dict, with_logs: bool) -> None:
        try:
            logs = feedback.collect_logs() if with_logs else ""
            feedback.send(feedback.build_payload(logs=logs, **args))
        except feedback.FeedbackError as e:
            self.failed.emit(e.code)
        except Exception:
            self.failed.emit("feedback_err_other")
        else:
            self.done.emit()


class _ContactRow(QtWidgets.QWidget):
    def __init__(self, on_remove, kind="Discord", value=""):
        super().__init__()
        lay = QtWidgets.QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.kind = QtWidgets.QComboBox()
        for key in feedback.CONTACT_TYPES:
            self.kind.addItem(i18n.t("feedback_contact_other")
                              if key == "Other" else key, key)
        index = self.kind.findData(kind)
        if index >= 0:
            self.kind.setCurrentIndex(index)
        self.kind.setFixedWidth(120)
        self.kind.currentIndexChanged.connect(lambda _i: self._hint())
        lay.addWidget(self.kind)
        self.value = QtWidgets.QLineEdit(value)
        self.value.setMaxLength(feedback.MAX_CONTACT)
        lay.addWidget(self.value, 1)
        remove = QtWidgets.QPushButton("✕")
        remove.setFixedWidth(34)
        remove.setToolTip(i18n.t("feedback_contact_remove"))
        remove.clicked.connect(lambda: on_remove(self))
        lay.addWidget(remove)
        self._hint()

    def _hint(self) -> None:
        self.value.setPlaceholderText(
            i18n.t(_CONTACT_HINTS.get(self.kind.currentData(), "")))

    def get(self) -> tuple[str, str]:
        return self.kind.currentData(), self.value.text().strip()


class FeedbackDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(i18n.t("feedback_title"))
        self.resize(600, 760)
        self._sending = False
        self._rows: list[_ContactRow] = []
        self._sender = _Sender(self)
        self._sender.done.connect(self._on_sent)
        self._sender.failed.connect(self._on_failed)

        outer = QtWidgets.QVBoxLayout(self)
        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(body)
        lay.setContentsMargins(4, 4, 8, 4)
        lay.setSpacing(8)
        self.scroll.setWidget(body)
        outer.addWidget(self.scroll, 1)

        intro = QtWidgets.QLabel(i18n.t("feedback_intro"))
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {NORD['dim']};")
        lay.addWidget(intro)

        lay.addWidget(self._caption("feedback_kind"))
        self.kind = QtWidgets.QComboBox()
        for key, icon in zip(feedback.KINDS, ("💡", "💬", "🐞", "❓")):
            self.kind.addItem(f"{icon}  {i18n.t('feedback_kind_' + key)}", key)
        self.kind.currentIndexChanged.connect(lambda _i: self._sync_sys())
        lay.addWidget(self.kind)

        lay.addWidget(self._caption("feedback_name"))
        self.name = QtWidgets.QLineEdit(settings.get_feedback_name())
        self.name.setMaxLength(feedback.MAX_NAME)
        self.name.setPlaceholderText(i18n.t("feedback_name_hint"))
        lay.addWidget(self.name)

        lay.addWidget(self._caption("feedback_subject"))
        self.title = QtWidgets.QLineEdit()
        self.title.setMaxLength(feedback.MAX_TITLE)
        self.title.setPlaceholderText(i18n.t("feedback_subject_hint"))
        self.title.textChanged.connect(self._sync)
        lay.addWidget(self.title)

        lay.addWidget(self._caption("feedback_text"))
        self.text = QtWidgets.QPlainTextEdit()
        self.text.setPlaceholderText(i18n.t("feedback_text_hint"))
        self.text.setMinimumHeight(160)
        self.text.textChanged.connect(self._on_text)
        lay.addWidget(self.text)
        self.count = QtWidgets.QLabel("")
        self.count.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
        self.count.setStyleSheet(f"color: {NORD['dim']};")
        lay.addWidget(self.count)

        lay.addWidget(self._caption("feedback_contact"))
        hint = QtWidgets.QLabel(i18n.t("feedback_contact_intro",
                                       count=feedback.MAX_CONTACTS))
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {NORD['dim']};")
        lay.addWidget(hint)
        self.rows_box = QtWidgets.QVBoxLayout()
        self.rows_box.setSpacing(6)
        lay.addLayout(self.rows_box)
        add_row = QtWidgets.QHBoxLayout()
        self.btn_add = QtWidgets.QPushButton()
        self.btn_add.clicked.connect(lambda: self._add_contact())
        add_row.addWidget(self.btn_add)
        add_row.addStretch(1)
        lay.addLayout(add_row)
        for item in settings.get_feedback_contacts():
            self._add_contact(item.get("type", "Other"), item.get("value", ""))
        self._sync_add()

        sys_row = QtWidgets.QHBoxLayout()
        self.chk_sys, self._sys_line, self._sys_label = self._wrap_check("")
        self.chk_sys.setToolTip(i18n.t("feedback_sys_tip"))
        self.chk_sys.toggled.connect(self._sync)
        sys_row.addWidget(self._sys_line, 1)
        self.btn_more = QtWidgets.QPushButton()
        self.btn_more.setCheckable(True)
        self.btn_more.toggled.connect(self._on_more)
        sys_row.addWidget(self.btn_more, 0, QtCore.Qt.AlignmentFlag.AlignTop)
        lay.addLayout(sys_row)

        self.preview = QtWidgets.QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setLineWrapMode(
            QtWidgets.QPlainTextEdit.LineWrapMode.NoWrap)
        self.preview.setMinimumHeight(200)
        self.preview.setVisible(False)
        lay.addWidget(self.preview)

        self.chk_consent, self._consent_line, _ = self._wrap_check(
            i18n.t("feedback_consent"))
        self.chk_consent.toggled.connect(self._sync)
        lay.addWidget(self._consent_line)
        note = QtWidgets.QLabel(i18n.t("feedback_privacy"))
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {NORD['dim']}; font-size: 11px;")
        lay.addWidget(note)
        lay.addStretch(1)

        self.status = QtWidgets.QLabel("")
        self.status.setWordWrap(True)
        outer.addWidget(self.status)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        cancel = QtWidgets.QPushButton(i18n.t("cancel"))
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        self.btn_send = QtWidgets.QPushButton("📨  " + i18n.t("feedback_send"))
        self.btn_send.setObjectName("primary")
        self.btn_send.clicked.connect(self._on_send)
        buttons.addWidget(self.btn_send)
        outer.addLayout(buttons)

        self._on_more(False)
        self._sync_sys()
        self._on_text()

    # ------------------------------------------------------------ Helfer
    @staticmethod
    def _caption(key: str) -> QtWidgets.QLabel:
        label = QtWidgets.QLabel(i18n.t(key))
        label.setStyleSheet("font-weight: 600;")
        return label

    @staticmethod
    def _wrap_check(text: str):
        """Haken mit umbrechendem Text. Eine QCheckBox bricht nie um und
        machte das Fenster sonst breiter als den Bildschirm."""
        box = QtWidgets.QCheckBox()
        label = QtWidgets.QLabel(text)
        label.setWordWrap(True)
        label.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        label.mousePressEvent = lambda _e: box.toggle()
        line = QtWidgets.QFrame()
        line.setObjectName("checkline")
        row = QtWidgets.QHBoxLayout(line)
        row.setContentsMargins(4, 4, 4, 4)
        row.setSpacing(8)
        row.addWidget(box, 0, QtCore.Qt.AlignmentFlag.AlignTop)
        row.addWidget(label, 1)
        return box, line, label

    def _kind(self) -> str:
        return self.kind.currentData()

    def _logs_needed(self) -> bool:
        return self._kind() in feedback.BUG_KINDS

    def _contacts(self) -> list[tuple[str, str]]:
        return [row.get() for row in self._rows]

    # ----------------------------------------------------------- Kontakte
    def _add_contact(self, kind="Discord", value="") -> None:
        if len(self._rows) >= feedback.MAX_CONTACTS:
            return
        row = _ContactRow(self._remove_contact, kind, value)
        self._rows.append(row)
        self.rows_box.addWidget(row)
        self._sync_add()
        if not value:
            row.value.setFocus()

    def _remove_contact(self, row: _ContactRow) -> None:
        if row in self._rows:
            self._rows.remove(row)
            self.rows_box.removeWidget(row)
            row.deleteLater()
        self._sync_add()

    def _sync_add(self) -> None:
        full = len(self._rows) >= feedback.MAX_CONTACTS
        self.btn_add.setEnabled(not full)
        self.btn_add.setText(i18n.t("feedback_contact_full") if full
                             else "＋  " + i18n.t("feedback_contact_add"))

    # ---------------------------------------------------------- Ereignisse
    def _sync_sys(self) -> None:
        key = ("feedback_sys_needed" if self._logs_needed()
               else "feedback_sys_optional")
        self._sys_label.setText(i18n.t("feedback_sys") + "  " + i18n.t(key))
        self._sync()

    def _on_text(self) -> None:
        text = self.text.toPlainText()
        if len(text) > feedback.MAX_TEXT:
            cursor = self.text.textCursor()
            pos = min(cursor.position(), feedback.MAX_TEXT)
            self.text.blockSignals(True)
            self.text.setPlainText(text[:feedback.MAX_TEXT])
            self.text.blockSignals(False)
            cursor = self.text.textCursor()
            cursor.setPosition(pos)
            self.text.setTextCursor(cursor)
            text = text[:feedback.MAX_TEXT]
        self.count.setText(f"{len(text)} / {feedback.MAX_TEXT}")
        self._sync()

    def _on_more(self, open_: bool) -> None:
        self.btn_more.setText(("⌄  " if open_ else "›  ")
                              + i18n.t("feedback_what_sent"))
        self.preview.setVisible(open_)
        if open_:
            info = "\n".join(f"{k}: {v}"
                             for k, v in feedback.system_info().items())
            self.preview.setPlainText(
                "=== System info ===\n" + info
                + "\n\n=== logs.txt ===\n" + feedback.collect_logs())

    def _missing(self) -> list[QtWidgets.QFrame]:
        pairs = [(self.chk_consent, self._consent_line)]
        if self._logs_needed():
            pairs.insert(0, (self.chk_sys, self._sys_line))
        return [line for box, line in pairs if not box.isChecked()]

    def _mark(self, lines) -> None:
        for line in (self._sys_line, self._consent_line):
            line.setStyleSheet(
                f"QFrame#checkline {{ border: 1px solid {NORD['yellow']};"
                " border-radius: 6px; }" if line in lines else "")
        if lines:
            QtCore.QTimer.singleShot(4000, lambda: self._mark([]))

    def _warn(self, key: str) -> None:
        self.status.setStyleSheet(f"color: {NORD['yellow']};")
        self.status.setText(i18n.t(key))

    def _sync(self) -> None:
        if not hasattr(self, "btn_send"):
            return
        self.btn_send.setEnabled(not self._sending)
        if self._sending:
            return
        self.status.setStyleSheet(f"color: {NORD['dim']};")
        problem = feedback.check(self._kind(), self.title.text(),
                                 self.text.toPlainText())
        typed = self.title.text() or self.text.toPlainText()
        self.status.setText(i18n.t(problem) if problem and typed else "")
        if not self._missing():
            self._mark([])

    def _on_send(self) -> None:
        problem = feedback.check(self._kind(), self.title.text(),
                                 self.text.toPlainText())
        if problem:
            self._warn(problem)
            field = self.title if problem == "feedback_err_title" else self.text
            self.scroll.ensureWidgetVisible(field)
            field.setFocus()
            return
        missing = self._missing()
        if missing:
            self._warn("feedback_need_logs" if self._sys_line in missing
                       else "feedback_need_consent")
            self.scroll.ensureWidgetVisible(self._consent_line)
            self._mark(missing)
            return
        attach = self.chk_sys.isChecked()
        args = dict(kind=self._kind(), title=self.title.text(),
                    text=self.text.toPlainText(), name=self.name.text(),
                    contacts=self._contacts(),
                    sysinfo=feedback.system_info() if attach else None)
        self._sending = True
        self.btn_send.setEnabled(False)
        self.btn_send.setText(i18n.t("feedback_sending"))
        self.status.setText("")
        self._sender.start(args, attach)

    def _on_sent(self) -> None:
        self._sending = False
        settings.set_feedback_name(self.name.text().strip())
        settings.set_feedback_contacts(
            feedback.clean_contacts(self._contacts()))
        QtWidgets.QMessageBox.information(self, self.windowTitle(),
                                          i18n.t("feedback_thanks"))
        self.accept()

    def _on_failed(self, code: str) -> None:
        self._sending = False
        self.btn_send.setText("📨  " + i18n.t("feedback_send"))
        self._sync()
        self.status.setStyleSheet(f"color: {NORD['yellow']};")
        self.status.setText(f"⚠️ {i18n.t(code)} {i18n.t('feedback_kept')}")
