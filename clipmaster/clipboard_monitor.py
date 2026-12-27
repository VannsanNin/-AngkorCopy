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
            # Private key headers
            re.compile(r'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----', re.IGNORECASE),
            re.compile(r'-----BEGIN PGP PRIVATE KEY BLOCK-----', re.IGNORECASE),
            # Common token formats
            re.compile(r'gh[pousr]_[A-Za-z0-9]{36,}'),
            re.compile(r'github_pat_[A-Za-z0-9_]{20,}'),
            re.compile(r'AKIA[0-9A-Z]{16}'),
            re.compile(r'ASIA[0-9A-Z]{16}'),
            re.compile(r'sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{20,}'),
            re.compile(r'xox[baprs]-[A-Za-z0-9-]{10,}'),
            re.compile(r'AIza[0-9A-Za-z_-]{35}'),
            re.compile(r'eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'),
            # key=value / key: value secrets. The key may be prefixed with
            # word characters (e.g. DB_PASSWORD=, AWS_SECRET_ACCESS_KEY=),
            # suffixed (e.g. SECRET_KEY=, PASSWORD_PROD=), or quoted JSON
            # (e.g. "password": "hunter2"). A trailing underscore continuation
            # is allowed so env-var style keys match, while plain English
            # words like "secretary: Bob" are not.
            re.compile(
                r'(?<![\w_])["\']?[\w.]*?'
                r'(password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|'
                r'private[_-]?key|client[_-]?secret|auth(?:[_-]?token)?|bearer)'
                r'(?:\b|_\w*)'
                r'["\']?\s*[:=]\s*["\']?\S+',
                re.IGNORECASE,
            ),
            # Connection strings with embedded credentials:
            # scheme://user:password@host (user may be empty: redis://:pw@...)
            re.compile(r'[a-zA-Z][a-zA-Z0-9+.-]*://[^:/\s@]*:[^/\s@]+@', re.IGNORECASE),
        ]

        self._password_hint_formats = {
            'application/x-kde-passwordManagerHint',
            'x-kde-passwordManagerHint',
        }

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
            sensitive = False
            if self.settings.exclude_sensitive:
                sensitive = self._clipboard_has_sensitive_hint() or self._is_sensitive(content)
            if sensitive:
                logger.debug("Ignored sensitive clipboard content")
                self._last_content = content
            else:
                self._last_content = content
                self.new_clipboard.emit(content)

    def _clipboard_has_sensitive_hint(self):
        try:
            clipboard = QGuiApplication.clipboard()
            mime_data = clipboard.mimeData()
        except Exception:
            return False
        if mime_data is None:
            return False

        for fmt in self._password_hint_formats:
            if mime_data.hasFormat(fmt):
                return True

        for fmt in mime_data.formats():
            low = fmt.lower()
            if ('password' in low or 'secret' in low or 'credential' in low) and \
                    'text/plain' not in low and 'text/html' not in low:
                return True
        return False

    def _is_sensitive(self, content):
        for pattern in self._sensitive_patterns:
            if pattern.search(content):
                return True
        return False

    def reset_last_content(self):
        """Forget the last clipboard content so the same text can be copied again.

        Called after an entry is deleted or the history is cleared, so that
        re-copying that text creates a new history entry instead of being
        ignored as a duplicate.
        """
        self._last_content = ''