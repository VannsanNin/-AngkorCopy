import logging

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QMenu, QMessageBox, QSystemTrayIcon

logger = logging.getLogger(__name__)


def _create_app_icon():
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(74, 144, 217))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(4, 4, 56, 56, 8, 8)
    painter.setPen(QColor(255, 255, 255))
    font = QFont('Ubuntu', 28, QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, 'A')
    painter.end()
    return QIcon(pixmap)


class TrayIcon(QSystemTrayIcon):
    show_requested = pyqtSignal()
    quit_requested = pyqtSignal()
    clear_history_requested = pyqtSignal()
    export_history_requested = pyqtSignal()
    toggle_dark_mode_requested = pyqtSignal(bool)
    start_on_login_changed = pyqtSignal(bool)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._setup_icon()
        self._setup_menu()
        self.activated.connect(self._on_activated)

    def _setup_icon(self):
        icon = _create_app_icon()
        self.setIcon(icon)
        self.setToolTip('AngkorCopy - Clipboard History')

    def _setup_menu(self):
        menu = QMenu()

        self._show_action = QAction('Show History', self)
        self._show_action.triggered.connect(self.show_requested.emit)
        menu.addAction(self._show_action)

        menu.addSeparator()

        self._clear_action = QAction('Clear History', self)
        self._clear_action.triggered.connect(self._confirm_clear)
        menu.addAction(self._clear_action)

        self._export_action = QAction('Export History', self)
        self._export_action.triggered.connect(self.export_history_requested.emit)
        menu.addAction(self._export_action)

        menu.addSeparator()

        self._dark_mode_action = QAction('Dark Mode', self)
        self._dark_mode_action.setCheckable(True)
        self._dark_mode_action.setChecked(self._settings.dark_mode)
        self._dark_mode_action.triggered.connect(self._on_dark_mode_toggle)
        menu.addAction(self._dark_mode_action)

        self._start_on_login_action = QAction('Start on login', self)
        self._start_on_login_action.setCheckable(True)
        self._start_on_login_action.setChecked(self._settings.start_on_login)
        self._start_on_login_action.triggered.connect(self._on_start_on_login_toggle)
        menu.addAction(self._start_on_login_action)

        menu.addSeparator()

        quit_action = QAction('Quit', self)
        quit_action.triggered.connect(self.quit_requested.emit)
        menu.addAction(quit_action)

        self.setContextMenu(menu)

    def _on_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.DoubleClick,
                      QSystemTrayIcon.ActivationReason.Trigger):
            self.show_requested.emit()

    def _confirm_clear(self):
        reply = QMessageBox.question(
            None, 'Clear History',
            'Delete all clipboard history? (Pinned items will be kept)',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.clear_history_requested.emit()

    def _on_dark_mode_toggle(self, checked):
        self._settings.dark_mode = checked
        self.toggle_dark_mode_requested.emit(checked)

    def _on_start_on_login_toggle(self, checked):
        self._settings.start_on_login = checked
        self.start_on_login_changed.emit(checked)
