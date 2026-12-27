import sys

from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtTest import QSignalSpy

from clipmaster.clipboard_monitor import ClipboardMonitor
from clipmaster.database import Database
from clipmaster.main import AngkorCopyApplication
from clipmaster.settings import Settings
from clipmaster.ui.main_window import ClipboardPopup


class DummySettings:
    exclude_sensitive = False


def test_reset_last_content_forgets_previous_content():
    cm = ClipboardMonitor(DummySettings())
    cm._last_content = "copy me again"
    cm.reset_last_content()
    assert cm._last_content == ""


def test_same_content_copied_again_after_reset(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    app = QApplication(sys.argv)
    cm = ClipboardMonitor(DummySettings())
    emitted = []
    cm.new_clipboard.connect(lambda c: emitted.append(c))

    clipboard = QGuiApplication.clipboard()

    clipboard.setText("copy me again")
    cm._on_clipboard_changed()
    assert emitted == ["copy me again"]

    # Re-copying the same text is ignored as a duplicate
    clipboard.setText("copy me again")
    cm._on_clipboard_changed()
    assert emitted == ["copy me again"]

    # After a delete/clear (reset), the same text is copied again
    cm.reset_last_content()
    clipboard.setText("copy me again")
    cm._on_clipboard_changed()
    assert emitted == ["copy me again", "copy me again"]


def test_popup_emits_entries_removed_on_delete(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    app = QApplication(sys.argv)
    db = Database(str(tmp_path / "db.sqlite"))
    db.add_entry("to be deleted")
    popup = ClipboardPopup(db, Settings())

    spy = QSignalSpy(popup.entries_removed)
    entry_id = db.get_history()[0]["id"]
    popup._on_item_action(entry_id, "delete")

    assert len(spy) == 1
    assert db.get_entry_count() == 0


def test_popup_emits_entries_removed_on_clear_all(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    app = QApplication(sys.argv)
    db = Database(str(tmp_path / "db.sqlite"))
    db.add_entry("to be cleared")
    popup = ClipboardPopup(db, Settings())

    spy = QSignalSpy(popup.entries_removed)
    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes
    )
    popup._clear_all()

    assert len(spy) == 1
    assert db.get_entry_count() == 0


def test_tray_clear_history_resets_monitor(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    app = QApplication(sys.argv)
    angkor = AngkorCopyApplication()
    angkor._monitor = ClipboardMonitor(angkor._settings)
    angkor._monitor._last_content = "deleted text"

    angkor._clear_history()

    assert angkor._monitor._last_content == ""
