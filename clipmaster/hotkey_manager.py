import logging
import ast
import shutil
import subprocess
from PyQt6.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)


class HotkeyManager(QObject):
    hotkey_triggered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._backend = None
        self._listener = None
        self._keyboard_hook = None

    def start(self):
        self._disable_gnome_super_v_conflict()
        if self._try_keyboard_library():
            logger.info("Hotkey backend: keyboard")
        elif self._try_pynput():
            logger.info("Hotkey backend: pynput")
        else:
            logger.warning(
                "No global hotkey backend available. "
                "Install keyboard library or run with sudo."
            )

    def stop(self):
        if self._keyboard_hook is not None:
            try:
                import keyboard
                keyboard.remove_hotkey(self._keyboard_hook)
            except Exception:
                pass
        if self._listener:
            try:
                self._listener.stop()
            except Exception:
                pass

    def _try_keyboard_library(self):
        try:
            import keyboard

            def on_activate():
                logger.info("Super+V hotkey detected by keyboard library")
                self.hotkey_triggered.emit()

            self._keyboard_hook = keyboard.add_hotkey(
                'windows+v',
                on_activate,
                suppress=True,
            )
            self._backend = 'keyboard'
            return True
        except ImportError:
            logger.debug("keyboard library not available")
            return False
        except Exception as e:
            logger.debug("keyboard library hotkey failed: %s", e)
            return False

    def _try_pynput(self):
        try:
            from pynput import keyboard as kb

            def on_activate():
                logger.info("Super+V hotkey detected by pynput")
                self.hotkey_triggered.emit()

            self._listener = kb.GlobalHotKeys({'<cmd>+v': on_activate})
            self._listener.daemon = True
            self._listener.start()
            self._backend = 'pynput'
            return True
        except ImportError:
            logger.debug("pynput not available")
            return False
        except Exception as e:
            logger.warning("pynput GlobalHotKeys failed: %s", e)
            return False

    def _disable_gnome_super_v_conflict(self):
        if not shutil.which('gsettings'):
            return

        schema = 'org.gnome.shell.keybindings'
        key = 'toggle-message-tray'
        reserved_shortcuts = {'<super>v', '<mod4>v'}

        try:
            current = subprocess.run(
                ['gsettings', 'get', schema, key],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            shortcuts = ast.literal_eval(current)
        except (OSError, subprocess.CalledProcessError, SyntaxError, ValueError) as e:
            logger.debug("Could not read GNOME Super+V shortcut: %s", e)
            return

        if not isinstance(shortcuts, list):
            return

        filtered_shortcuts = [
            shortcut for shortcut in shortcuts
            if str(shortcut).lower() not in reserved_shortcuts
        ]
        if filtered_shortcuts == shortcuts:
            return

        value = str(filtered_shortcuts) if filtered_shortcuts else '[]'
        try:
            subprocess.run(
                ['gsettings', 'set', schema, key, value],
                check=True,
                capture_output=True,
                text=True,
            )
            logger.info("Disabled GNOME message tray shortcut conflict for Super+V")
        except (OSError, subprocess.CalledProcessError) as e:
            logger.warning("Could not disable GNOME Super+V shortcut conflict: %s", e)
