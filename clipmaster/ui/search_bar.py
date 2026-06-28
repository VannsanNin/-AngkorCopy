from PyQt6.QtCore import QEvent, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLineEdit, QWidget


class SearchBar(QWidget):
    search_changed = pyqtSignal(str)
    key_pressed = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText('Search clipboard history...')
        self._search_input.setAccessibleName('Search clipboard history')
        self._search_input.setClearButtonEnabled(True)
        self._search_input.installEventFilter(self)
        self._search_input.textChanged.connect(self._on_text_changed)
        layout.addWidget(self._search_input)

        self.setStyleSheet("""
            QLineEdit {
                padding: 8px 12px;
                border: 1px solid #555;
                border-radius: 6px;
                font-size: 14px;
                background: palette(base);
                color: palette(text);
            }
            QLineEdit:focus {
                border-color: #4a90d9;
            }
        """)

    def _on_text_changed(self, text):
        self.search_changed.emit(text)

    def eventFilter(self, source, event):
        if source is self._search_input and event.type() == QEvent.Type.KeyPress:
            self.key_pressed.emit(event)
            if event.isAccepted():
                return True
        return super().eventFilter(source, event)

    def setFocus(self):
        self._search_input.setFocus()
        self._search_input.selectAll()

    def text(self):
        return self._search_input.text()

    def clear(self):
        self._search_input.clear()
