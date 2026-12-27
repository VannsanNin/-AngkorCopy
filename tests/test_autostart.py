import sys

from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QApplication

from clipmaster.main import AngkorCopyApplication
from clipmaster.settings import Settings
from clipmaster.tray_icon import TrayIcon


def test_start_on_login_settings_roundtrip(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    settings = Settings()
    assert settings.start_on_login is True

    settings.start_on_login = False
    assert settings.start_on_login is False

    # Value persists across Settings instances
    settings = Settings()
    assert settings.start_on_login is False

    settings.start_on_login = True
    assert settings.start_on_login is True


def test_start_on_login_tray_menu(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    app = QApplication([])
    settings = Settings()
    tray = TrayIcon(settings)

    action = next(
        (a for a in tray.findChildren(QAction) if a.text() == 'Start on login'),
        None,
    )
    assert action is not None
    assert action.isCheckable()
    assert action.isChecked() is True

    action.triggered.emit(False)
    assert settings.start_on_login is False

    action.triggered.emit(True)
    assert settings.start_on_login is True


def test_start_on_login_autostart_desktop(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    app = QApplication([])
    angkor = AngkorCopyApplication()

    autostart = home / ".config" / "autostart" / "angkorcopy.desktop"
    assert not autostart.exists()

    angkor._settings.start_on_login = True
    angkor._setup_autostart()
    assert autostart.exists()
    content = autostart.read_text()
    assert f'Exec="{sys.executable}" -m clipmaster.main' in content
    assert "X-GNOME-Autostart-enabled=true" in content

    angkor._settings.start_on_login = False
    angkor._setup_autostart()
    assert not autostart.exists()
