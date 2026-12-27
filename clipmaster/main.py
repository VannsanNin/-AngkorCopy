#!/usr/bin/env python3
import logging
import os
import shutil
import sys
import ast
import signal
import subprocess

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QPalette, QColor
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QMessageBox

from clipmaster.clipboard_monitor import ClipboardMonitor
from clipmaster.database import Database
from clipmaster.hotkey_manager import HotkeyManager
from clipmaster.settings import Settings
from clipmaster.tray_icon import TrayIcon
from clipmaster.ui.main_window import ClipboardPopup

logger = logging.getLogger(__name__)
SERVER_NAME = 'angkorcopy'


def send_local_command(command):
    socket = QLocalSocket()
    socket.connectToServer(SERVER_NAME)
    if not socket.waitForConnected(200):
        return False

    socket.write(command.encode('utf-8'))
    socket.flush()
    socket.waitForBytesWritten(200)
    socket.disconnectFromServer()
    return True


class LocalCommandServer(QObject):
    command_received = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._on_new_connection)

    def start(self):
        if self._server.listen(SERVER_NAME):
            return True

        QLocalServer.removeServer(SERVER_NAME)
        if self._server.listen(SERVER_NAME):
            return True

        logger.warning("Could not start local command server: %s", self._server.errorString())
        return False

    def stop(self):
        self._server.close()
        QLocalServer.removeServer(SERVER_NAME)

    def _on_new_connection(self):
        while self._server.hasPendingConnections():
            socket = self._server.nextPendingConnection()
            socket.waitForReadyRead(200)
            command = bytes(socket.readAll()).decode('utf-8').strip()
            socket.disconnectFromServer()
            if command:
                self.command_received.emit(command)


class AngkorCopyApplication:
    def __init__(self, initial_command=None):
        self._initial_command = initial_command
        self._settings = Settings()
        self._db = Database()
        self._app = None
        self._popup = None
        self._monitor = None
        self._hotkey_manager = None
        self._tray_icon = None
        self._command_server = None

    def run(self):
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        self._app = QApplication(sys.argv)
        self._app.setApplicationName('AngkorCopy')
        self._app.setApplicationDisplayName('AngkorCopy')
        self._app.setOrganizationName('AngkorCopy')
        self._app.setQuitOnLastWindowClosed(False)

        self._apply_theme()

        self._popup = ClipboardPopup(self._db, self._settings)

        self._tray_icon = TrayIcon(self._settings, self._popup)
        self._tray_icon.show()

        self._setup_signals()
        self._setup_command_server()

        self._monitor = ClipboardMonitor(self._settings)
        self._monitor.new_clipboard.connect(self._on_new_clipboard)
        self._monitor.start()
        # The popup (UI) knows nothing about the monitor; it only emits a
        # signal when entries are removed, and the application resets the
        # monitor's last content so deleted text can be copied again.
        self._popup.entries_removed.connect(self._monitor.reset_last_content)

        gnome_shortcut_configured = self._setup_gnome_shortcut()

        self._hotkey_manager = HotkeyManager()
        if gnome_shortcut_configured:
            logger.info("GNOME Super+V shortcut configured; skipping in-process hotkey listener")
        else:
            self._hotkey_manager.hotkey_triggered.connect(self._on_hotkey)
            self._hotkey_manager.start()

        self._setup_autostart()

        if self._initial_command:
            self._handle_local_command(self._initial_command)

        logger.info("AngkorCopy started")

        return self._app.exec()

    def _apply_theme(self):
        if self._settings.dark_mode:
            self._apply_dark_theme()
        else:
            self._apply_light_theme()

    def _apply_dark_theme(self):
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(30, 30, 30))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(220, 220, 220))
        palette.setColor(QPalette.ColorRole.Base, QColor(42, 42, 42))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(50, 50, 50))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(30, 30, 30))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(220, 220, 220))
        palette.setColor(QPalette.ColorRole.Text, QColor(220, 220, 220))
        palette.setColor(QPalette.ColorRole.Button, QColor(50, 50, 50))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(220, 220, 220))
        palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 0, 0))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(74, 144, 217))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.Link, QColor(74, 144, 217))
        self._app.setPalette(palette)
        self._app.setStyleSheet("""
            QToolTip { color: #dcdcdc; background-color: #2a2a2a; border: 1px solid #555; }
            QMenu { background-color: #2a2a2a; color: #dcdcdc; border: 1px solid #555; }
            QMenu::item:selected { background-color: #4a90d9; }
            QScrollBar:vertical {
                background: #2a2a2a; width: 8px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #555; border-radius: 4px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
        """)

    def _apply_light_theme(self):
        from PyQt6.QtWidgets import QApplication
        self._app.setPalette(QApplication.style().standardPalette())
        self._app.setStyleSheet("")

    def _setup_signals(self):
        self._tray_icon.show_requested.connect(self._show_popup)
        self._tray_icon.quit_requested.connect(self._quit)
        self._tray_icon.clear_history_requested.connect(self._clear_history)
        self._tray_icon.export_history_requested.connect(self._export_history)
        self._tray_icon.toggle_dark_mode_requested.connect(self._on_toggle_dark_mode)
        self._tray_icon.start_on_login_changed.connect(self._on_start_on_login_changed)

    def _on_new_clipboard(self, content):
        self._popup.add_new_entry(content)

    def _on_hotkey(self):
        self._show_popup()

    def _setup_command_server(self):
        self._command_server = LocalCommandServer(self._app)
        self._command_server.command_received.connect(self._handle_local_command)
        self._command_server.start()

    def _handle_local_command(self, command):
        if command in ('toggle', 'show'):
            self._show_popup()

    def _show_popup(self):
        logger.info("Hotkey triggered - showing popup")
        if self._popup.isVisible():
            logger.info("Popup already visible, closing")
            self._popup.close()
        else:
            self._popup.show_near_cursor()

    def _clear_history(self):
        self._db.clear_all()
        self._monitor.reset_last_content()

    def _export_history(self):
        from PyQt6.QtWidgets import QFileDialog
        filepath, _ = QFileDialog.getSaveFileName(
            self._popup, 'Export Clipboard History', 'clipboard_history.txt',
            'Text Files (*.txt);;All Files (*)'
        )
        if filepath:
            count = self._db.export_to_file(filepath)
            QMessageBox.information(
                self._popup, 'Export Complete',
                f'Exported {count} entries to:\n{filepath}'
            )

    def _on_toggle_dark_mode(self, enabled):
        self._apply_theme()
        self._popup.close()

    def _on_start_on_login_changed(self, enabled):
        # Apply immediately: install or remove the autostart .desktop file.
        self._settings.start_on_login = enabled
        self._setup_autostart()

    def _setup_autostart(self):
        if not self._settings.start_on_login:
            self._remove_autostart()
        else:
            self._install_autostart()

    def _install_autostart(self):
        autostart_dir = os.path.expanduser('~/.config/autostart')
        os.makedirs(autostart_dir, exist_ok=True)
        desktop_path = os.path.join(autostart_dir, 'angkorcopy.desktop')

        if not os.path.exists(desktop_path):
            module_path = os.path.abspath(__file__)
            executable = f'"{sys.executable}" -m clipmaster.main'
            workdir = os.path.dirname(os.path.dirname(module_path))

            content = f'''[Desktop Entry]
Type=Application
Name=AngkorCopy
Comment=Clipboard History Manager
Exec={executable}
Path={workdir}
Terminal=false
Categories=Utility;
X-GNOME-Autostart-enabled=true
'''
            try:
                with open(desktop_path, 'w') as f:
                    f.write(content)
                os.chmod(desktop_path, 0o755)
                logger.info("Auto-start configured at %s", desktop_path)
            except Exception as e:
                logger.warning("Could not install auto-start: %s", e)

    def _setup_gnome_shortcut(self):
        if os.environ.get('XDG_CURRENT_DESKTOP', '').lower().find('gnome') == -1:
            return False
        if not shutil.which('gsettings'):
            return False

        project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        entrypoint = os.path.join(project_dir, 'main.py')
        command = f'python3 {entrypoint} --toggle'
        custom_path = '/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/angkorcopy/'
        media_schema = 'org.gnome.settings-daemon.plugins.media-keys'
        custom_schema = f'{media_schema}.custom-keybinding'

        try:
            current = subprocess.run(
                ['gsettings', 'get', media_schema, 'custom-keybindings'],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            bindings = [] if current.startswith('@as') else ast.literal_eval(current)
            if custom_path not in bindings:
                bindings.append(custom_path)
                subprocess.run(
                    ['gsettings', 'set', media_schema, 'custom-keybindings', str(bindings)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
            subprocess.run(['gsettings', 'set', custom_schema + f':{custom_path}', 'name', 'AngkorCopy'], check=True)
            subprocess.run(['gsettings', 'set', custom_schema + f':{custom_path}', 'command', command], check=True)
            subprocess.run(['gsettings', 'set', custom_schema + f':{custom_path}', 'binding', '<Super>v'], check=True)
            subprocess.run(
                ['gsettings', 'set', 'org.gnome.shell.keybindings', 'toggle-message-tray', '[]'],
                check=True,
                capture_output=True,
                text=True,
            )
            logger.info("Configured GNOME Super+V shortcut for AngkorCopy")
            return True
        except (OSError, subprocess.CalledProcessError, SyntaxError, ValueError) as e:
            logger.warning("Could not configure GNOME Super+V shortcut: %s", e)
            return False

    def _remove_autostart(self):
        desktop_path = os.path.expanduser('~/.config/autostart/angkorcopy.desktop')
        try:
            if os.path.exists(desktop_path):
                os.remove(desktop_path)
                logger.info("Auto-start removed")
        except Exception as e:
            logger.warning("Could not remove auto-start: %s", e)

    def _quit(self):
        logger.info("Shutting down AngkorCopy")
        if self._command_server:
            self._command_server.stop()
        if self._monitor:
            self._monitor.stop()
        if self._hotkey_manager:
            self._hotkey_manager.stop()
        self._db.close()
        self._app.quit()


def setup_logging():
    log_dir = os.path.expanduser('~/.angkorcopy')
    os.makedirs(log_dir, exist_ok=True)
    try:
        os.chmod(log_dir, 0o700)
    except OSError:
        pass
    log_file = os.path.join(log_dir, 'angkorcopy.log')
    if os.path.exists(log_file):
        try:
            os.chmod(log_file, 0o600)
        except OSError:
            pass

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stderr),
        ]
    )
    try:
        os.chmod(log_file, 0o600)
    except OSError:
        pass


def main():
    setup_logging()
    initial_command = None
    if '--toggle' in sys.argv:
        if send_local_command('toggle'):
            return
        initial_command = 'show'
        sys.argv.remove('--toggle')
    elif '--show' in sys.argv:
        if send_local_command('show'):
            return
        initial_command = 'show'
        sys.argv.remove('--show')

    app = AngkorCopyApplication(initial_command)
    sys.exit(app.run())


if __name__ == '__main__':
    main()
