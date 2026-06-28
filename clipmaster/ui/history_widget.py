import re
from datetime import datetime

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QAction, QGuiApplication
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QVBoxLayout,
    QWidget,
    QAbstractItemView,
)


_URL_PATTERN = re.compile(
    r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+[-\w/?%&=~#.,;:+!*()]*',
    re.IGNORECASE
)
_EMAIL_PATTERN = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')


class ClipboardItemWidget(QWidget):
    item_copied = pyqtSignal(int, str)
    item_deleted = pyqtSignal(int)
    item_pinned = pyqtSignal(int, bool)

    def __init__(self, entry, parent=None):
        super().__init__(parent)
        self._entry = entry
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(2)

        content = self._entry['content']
        display_text = content[:120] + '...' if len(content) > 120 else content
        display_text = display_text.replace('\n', ' ').replace('\r', ' ')

        header = QHBoxLayout()

        self._text_label = QLabel(display_text)
        self._text_label.setWordWrap(True)
        self._text_label.setMinimumHeight(20)

        if _URL_PATTERN.search(content):
            self._text_label.setStyleSheet("color: #4a90d9;")
        elif _EMAIL_PATTERN.search(content):
            self._text_label.setStyleSheet("color: #e8a04a;")

        header.addWidget(self._text_label, 1)

        if self._entry['is_pinned']:
            pin_label = QLabel('📌')
            pin_label.setStyleSheet("font-size: 14px;")
            header.addWidget(pin_label)

        layout.addLayout(header)

        ts = datetime.fromtimestamp(self._entry['created_at'])
        time_str = ts.strftime('%I:%M %p').lstrip('0')
        date_str = ts.strftime('%b %d, %Y')
        full_time = f"{time_str}  {date_str}"

        meta = QHBoxLayout()
        self._time_label = QLabel(full_time)
        self._time_label.setStyleSheet("color: #888; font-size: 11px;")
        meta.addWidget(self._time_label)

        meta.addStretch()

        content_type_label = QLabel()
        if _URL_PATTERN.search(content):
            content_type_label.setText('🔗')
        elif _EMAIL_PATTERN.search(content):
            content_type_label.setText('📧')

        content_type_label.setStyleSheet("font-size: 12px;")
        meta.addWidget(content_type_label)

        layout.addLayout(meta)

        self.setStyleSheet("""
            ClipboardItemWidget {
                border-bottom: 1px solid #333;
            }
            ClipboardItemWidget:hover {
                background: palette(highlight);
            }
        """)

    def entry_id(self):
        return self._entry['id']

    def content(self):
        return self._entry['content']

    def is_pinned(self):
        return bool(self._entry['is_pinned'])


class HistoryWidget(QListWidget):
    item_selected = pyqtSignal(int, str)
    paste_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSpacing(0)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMouseTracking(True)

        self.setStyleSheet("""
            QListWidget {
                background: palette(base);
                border: none;
                outline: none;
            }
            QListWidget::item {
                border-bottom: 1px solid palette(mid);
            }
            QListWidget::item:selected {
                background: palette(highlight);
                color: palette(highlighted-text);
            }
            QListWidget::item:hover {
                background: palette(light);
            }
        """)

        self.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

    def populate(self, entries):
        self.clear()
        for entry in entries:
            widget = ClipboardItemWidget(entry)
            item = QListWidgetItem()
            item.setSizeHint(widget.sizeHint())
            self.addItem(item)
            self.setItemWidget(item, widget)
            self._update_item_height(item, widget)
            item.setData(Qt.ItemDataRole.UserRole, entry['id'])
            item.setData(Qt.ItemDataRole.UserRole + 1, entry['content'])

    def _update_item_height(self, item, widget):
        widget.adjustSize()
        height = widget.sizeHint().height()
        item.setSizeHint(QSize(item.sizeHint().width(), height + 4))

    def _on_item_double_clicked(self, item):
        content = item.data(Qt.ItemDataRole.UserRole + 1)
        if content:
            clipboard = QGuiApplication.clipboard()
            clipboard.setText(content)
            self.paste_requested.emit(content)

    def _show_context_menu(self, pos):
        item = self.itemAt(pos)
        if not item:
            return

        entry_id = item.data(Qt.ItemDataRole.UserRole)
        content = item.data(Qt.ItemDataRole.UserRole + 1)
        widget = self.itemWidget(item)
        is_pinned = widget.is_pinned() if widget else False

        menu = QMenu(self)

        copy_action = menu.addAction('📋 Copy')
        pin_action = menu.addAction('📌 Unpin' if is_pinned else '📌 Pin')
        delete_action = menu.addAction('🗑️ Delete')

        menu.addSeparator()

        copy_to_action = menu.addAction('📄 Copy to...')

        action = menu.exec(self.mapToGlobal(pos))

        if action == copy_action:
            clipboard = QGuiApplication.clipboard()
            clipboard.setText(content)
        elif action == pin_action:
            self.item_selected.emit(entry_id, 'pin')
        elif action == delete_action:
            reply = QMessageBox.question(
                self, 'Delete', 'Delete this clipboard entry?',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.item_selected.emit(entry_id, 'delete')
        elif action == copy_to_action:
            self.item_selected.emit(entry_id, 'copy_full')

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            current = self.currentItem()
            if current:
                content = current.data(Qt.ItemDataRole.UserRole + 1)
                if content:
                    clipboard = QGuiApplication.clipboard()
                    clipboard.setText(content)
                    self.paste_requested.emit(content)
        elif event.key() == Qt.Key.Key_Up:
            row = self.currentRow()
            if row > 0:
                self.setCurrentRow(row - 1)
        elif event.key() == Qt.Key.Key_Down:
            row = self.currentRow()
            if row < self.count() - 1:
                self.setCurrentRow(row + 1)
        else:
            super().keyPressEvent(event)
