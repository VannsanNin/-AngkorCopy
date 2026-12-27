import logging

from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QCursor, QGuiApplication, QPainter, QPen, QPalette
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from clipmaster.ui.history_widget import HistoryWidget
from clipmaster.ui.search_bar import SearchBar

logger = logging.getLogger(__name__)


class DragHandle(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(24)
        self.setStyleSheet("""
            DragHandle {
                background: palette(mid);
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }
            DragHandle:hover {
                background: palette(dark);
            }
        """)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = self.palette()
        painter = QPainter(self)
        painter.setPen(QPen(p.color(QPalette.ColorRole.Midlight), 2))
        x = self.width() // 2 - 20
        for i in range(5):
            painter.drawLine(x + i * 10, 8, x + i * 10 + 4, 8)
            painter.drawLine(x + i * 10, 14, x + i * 10 + 4, 14)
        painter.end()


class ClipboardPopup(QDialog):
    entries_removed = pyqtSignal()

    def __init__(self, database, settings, parent=None):
        super().__init__(parent)
        self._db = database
        self._settings = settings
        self._search_active = False
        self._current_items = []
        self._drag_pos = None

        self._setup_window()
        self._setup_ui()
        self._setup_connections()
        self._load_history()

    def _setup_window(self):
        self.setWindowTitle('Clipboard History')
        self.setWindowFlags(
            Qt.WindowType.Tool |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        width = self._settings.popup_width
        height = self._settings.popup_height
        self.resize(width, height)

        self.setStyleSheet("""
            QDialog {
                background: palette(window);
                border: 1px solid palette(mid);
                border-radius: 8px;
            }
        """)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._drag_handle = DragHandle(self)
        self._drag_handle.mousePressEvent = self._drag_mouse_press
        self._drag_handle.mouseMoveEvent = self._drag_mouse_move
        self._drag_handle.mouseReleaseEvent = self._drag_mouse_release
        layout.addWidget(self._drag_handle)

        self._search_bar = SearchBar()
        layout.addWidget(self._search_bar)

        self._history_widget = HistoryWidget()
        layout.addWidget(self._history_widget, 1)

        footer = QHBoxLayout()
        footer.setContentsMargins(12, 6, 12, 6)

        self._count_label = QLabel()
        self._count_label.setStyleSheet("color: #888; font-size: 11px;")
        footer.addWidget(self._count_label)

        footer.addStretch()

        self._clear_btn = QPushButton('Clear All')
        self._clear_btn.setFixedHeight(28)
        self._clear_btn.setStyleSheet("""
            QPushButton {
                padding: 4px 12px;
                border: 1px solid #555;
                border-radius: 4px;
                background: transparent;
                color: palette(text);
                font-size: 12px;
            }
            QPushButton:hover {
                background: #c0392b;
                color: white;
                border-color: #c0392b;
            }
        """)
        self._clear_btn.clicked.connect(self._clear_all)
        footer.addWidget(self._clear_btn)

        self._export_btn = QPushButton('Export')
        self._export_btn.setFixedHeight(28)
        self._export_btn.setStyleSheet("""
            QPushButton {
                padding: 4px 12px;
                border: 1px solid #555;
                border-radius: 4px;
                background: transparent;
                color: palette(text);
                font-size: 12px;
            }
            QPushButton:hover {
                background: palette(highlight);
                color: palette(highlighted-text);
            }
        """)
        self._export_btn.clicked.connect(self._export_history)
        footer.addWidget(self._export_btn)

        layout.addLayout(footer)

        self.setTabOrder(self._search_bar, self._history_widget)

    def _setup_connections(self):
        self._search_bar.search_changed.connect(self._on_search)
        self._search_bar.key_pressed.connect(self._on_search_key)

        self._history_widget.item_selected.connect(self._on_item_action)
        self._history_widget.paste_requested.connect(self._on_paste_requested)

    def _load_history(self):
        self._current_items = list(self._db.get_history(limit=100))
        self._history_widget.populate(self._current_items)
        self._update_count()

    def _on_search(self, text):
        self._search_active = bool(text)
        if self._search_active:
            self._current_items = list(self._db.search_entries(text))
        else:
            self._current_items = list(self._db.get_history(limit=100))
        self._history_widget.populate(self._current_items)
        self._update_count()

    def _on_search_key(self, event):
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self._history_widget.setFocus()
            if self._history_widget.count() > 0:
                row = 0 if event.key() == Qt.Key.Key_Down else self._history_widget.count() - 1
                self._history_widget.setCurrentRow(row)
            event.accept()
        elif event.key() == Qt.Key.Key_Escape:
            self.close()

    def _on_item_action(self, entry_id, action):
        if action == 'delete':
            self._db.delete_entry(entry_id)
            self._load_history()
            self.entries_removed.emit()
        elif action == 'pin':
            entry = next((e for e in self._current_items if e['id'] == entry_id), None)
            if entry:
                self._db.pin_entry(entry_id, not entry['is_pinned'])
                self._load_history()

    def _on_paste_requested(self, content):
        self.close()
        # Give the popup time to close before simulating the paste, so the
        # target window receives the Ctrl+V (or wtype/ydotool keys).
        QTimer.singleShot(150, self._simulate_paste)

    def _simulate_paste(self):
        if self._try_wtype_paste():
            return
        if self._try_ydotool_paste():
            return
        try:
            from pynput.keyboard import Key, Controller
            kb = Controller()
            kb.press(Key.ctrl)
            kb.press('v')
            kb.release('v')
            kb.release(Key.ctrl)
            return
        except Exception:
            pass
        logger.info("No paste method available; text copied to clipboard, press Ctrl+V manually")

    @staticmethod
    def _try_wtype_paste():
        try:
            import subprocess
            subprocess.run(
                ['wtype', '-M', 'ctrl', '-k', 'v', '-m', 'ctrl'],
                check=True, capture_output=True, timeout=2
            )
            return True
        except Exception:
            return False

    @staticmethod
    def _try_ydotool_paste():
        try:
            import subprocess
            subprocess.run(['ydotool', 'key', '29:1', '47:1', '47:0', '29:0'], check=True, capture_output=True, timeout=2)
            return True
        except Exception:
            return False

    def _clear_all(self):
        from PyQt6.QtWidgets import QMessageBox
        reply = QMessageBox.question(
            self, 'Clear History',
            'Delete all clipboard history? (Pinned items will be kept)',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._db.clear_all()
            self._load_history()
            self.entries_removed.emit()

    def _export_history(self):
        from PyQt6.QtWidgets import QFileDialog
        filepath, _ = QFileDialog.getSaveFileName(
            self, 'Export Clipboard History', 'clipboard_history.txt',
            'Text Files (*.txt);;All Files (*)'
        )
        if filepath:
            count = self._db.export_to_file(filepath)
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.information(
                self, 'Export Complete',
                f'Exported {count} entries to:\n{filepath}'
            )

    def _update_count(self):
        count = len(self._current_items)
        pinned = sum(1 for e in self._current_items if e['is_pinned'])
        parts = []
        if pinned:
            parts.append(f'{pinned} pinned')
        parts.append(f'{count} items')
        self._count_label.setText('  '.join(parts))

    def add_new_entry(self, content):
        self._db.add_entry(content)
        self._db.cleanup_old_entries(self._settings.max_entries)
        if not self._search_active:
            self._current_items = list(self._db.get_history(limit=100))
            self._history_widget.populate(self._current_items)
            self._update_count()

    def show_near_cursor(self):
        cursor_pos = QCursor.pos()
        logger.info("Showing popup at cursor position: %s", cursor_pos)
        screen = QGuiApplication.screenAt(cursor_pos)
        if screen:
            screen_geo = screen.availableGeometry()
            x = cursor_pos.x() + 10
            y = cursor_pos.y() + 10

            if x + self.width() > screen_geo.right():
                x = screen_geo.right() - self.width()
            if y + self.height() > screen_geo.bottom():
                y = screen_geo.bottom() - self.height()
            if x < screen_geo.left():
                x = screen_geo.left()
            if y < screen_geo.top():
                y = screen_geo.top()

            self.move(x, y)
            logger.info("Moved popup to: (%d, %d), size: (%d, %d)", x, y, self.width(), self.height())
        else:
            logger.warning("No screen found at cursor position")

        self._load_history()
        self._search_bar.clear()
        self._search_active = False
        self.show()
        self.raise_()
        if self._history_widget.count() > 0:
            self._history_widget.setFocus()
            self._history_widget.setCurrentRow(0)
        else:
            self._search_bar.setFocus()
        logger.info("Popup shown, isVisible: %s, isActive: %s", self.isVisible(), self.isActiveWindow())

    def _drag_mouse_press(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint()
            self._drag_handle.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()

    def _drag_mouse_move(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            delta = event.globalPosition().toPoint() - self._drag_pos
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self._drag_pos = event.globalPosition().toPoint()
            event.accept()

    def _drag_mouse_release(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = None
            self._drag_handle.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self.hide()
        event.ignore()
