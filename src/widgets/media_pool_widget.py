import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QListWidgetItem, QPushButton, QLabel, QFileDialog,
)
from PyQt6.QtCore import pyqtSignal, Qt


class PanelLabel(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setFixedHeight(28)
        self.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.setContentsMargins(8, 0, 0, 0)
        self.setStyleSheet(
            "background: #1e1e26;"
            "color: #888;"
            "font-size: 10px;"
            "font-weight: bold;"
            "letter-spacing: 1.5px;"
            "border-bottom: 1px solid #2a2a35;"
        )


class MediaPoolWidget(QWidget):
    file_added    = pyqtSignal(str)
    file_selected = pyqtSignal(str)

    _FILTER = (
        "Media (*.mp4 *.mov *.mkv *.avi *.webm *.mp3 *.wav *.flac)"
        ";;All Files (*)"
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(200)
        self.setMaximumWidth(280)
        self.setStyleSheet("background: #1a1a22;")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(PanelLabel("MEDIA POOL"))

        self._list = QListWidget()
        self._list.setStyleSheet("""
            QListWidget {
                background: #1a1a22;
                border: none;
                color: #ccc;
                font-size: 12px;
                outline: none;
            }
            QListWidget::item {
                padding: 8px 10px;
                border-bottom: 1px solid #22222c;
            }
            QListWidget::item:selected {
                background: #1e3a5f;
                color: #fff;
            }
            QListWidget::item:hover {
                background: #252530;
            }
        """)
        self._list.itemSelectionChanged.connect(self._on_select)
        layout.addWidget(self._list)

        btn_bar = QWidget()
        btn_bar.setFixedHeight(40)
        btn_bar.setStyleSheet("background: #16161e; border-top: 1px solid #2a2a35;")
        btn_layout = QHBoxLayout(btn_bar)
        btn_layout.setContentsMargins(8, 4, 8, 4)

        btn = QPushButton("+ Import")
        btn.setFixedHeight(28)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet("""
            QPushButton {
                background: #1e3a5f;
                color: #4da6ff;
                border: 1px solid #2a5090;
                border-radius: 3px;
                font-size: 12px;
                font-weight: bold;
                padding: 0 12px;
            }
            QPushButton:hover { background: #254a78; }
            QPushButton:pressed { background: #162d4a; }
        """)
        btn.clicked.connect(self._import)
        btn_layout.addWidget(btn)
        layout.addWidget(btn_bar)

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Media", "", self._FILTER
        )
        if path:
            self.add_file(path)
            self.file_added.emit(path)

    def add_file(self, path: str):
        for i in range(self._list.count()):
            if self._list.item(i).data(Qt.ItemDataRole.UserRole) == path:
                return
        name = os.path.basename(path)
        ext  = os.path.splitext(name)[1].upper().lstrip(".")
        item = QListWidgetItem()
        item.setText(f"{name}\n{ext}")
        item.setData(Qt.ItemDataRole.UserRole, path)
        item.setToolTip(path)
        self._list.addItem(item)

    def _on_select(self):
        items = self._list.selectedItems()
        if items:
            path = items[0].data(Qt.ItemDataRole.UserRole)
            if path:
                self.file_selected.emit(path)
