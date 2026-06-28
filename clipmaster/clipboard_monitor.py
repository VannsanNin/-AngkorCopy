import re
import logging

from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from PyQt6.QtGui import QGuiApplication

logger = logging.getLogger(__name__)


class ClipboardMonitor(QObject):
    new_clipboard = pyqtSignal(str)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self._last_content = ''
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.timeout.connect(self._on_clipboard_changed)

        self._sensitive_patterns = [
            re.compile(r'^(password|secret|token|api[_-]?key|auth|bearer)', re.IGNORECASE),
            re.compile(r'.*(password|passwd|pwd)\s*[:=]\s*\S+', re.IGNORECASE),
            re.compile(r'.*(secret|token|api[_-]?key)\s*[:=]\s*\S+', re.IGNORECASE),
        ]

    def start(self):
        clipboard = QGuiApplication.clipboard()
        clipboard.dataChanged.connect(self._on_data_changed)
        try:
            initial = clipboard.text() or ''
            self._last_content = initial
        except Exception as e:
            logger.warning("Initial clipboard read failed: %s", e)
            self._last_content = ''

    def stop(self):
        clipboard = QGuiApplication.clipboard()
        try:
            clipboard.dataChanged.disconnect(self._on_data_changed)
        except Exception:
            pass
        self._debounce_timer.stop()

    def _on_data_changed(self):
        self._debounce_timer.start(200)

    def _on_clipboard_changed(self):
        try:
            clipboard = QGuiApplication.clipboard()
            content = clipboard.text() or ''
        except Exception as e:
            logger.debug("Clipboard read error: %s", e)
            return

        if not content or content == self._last_content:
            return

        if content != self._last_content:
            if self.settings.exclude_sensitive and self._is_sensitive(content):
                logger.debug("Ignored sensitive clipboard content")
                self._last_content = content
            else:
                self._last_content = content
                self.new_clipboard.emit(content)

    def _is_sensitive(self, content):
        for pattern in self._sensitive_patterns:
            if pattern.search(content):
                return True
        return False
