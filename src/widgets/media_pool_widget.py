"""
Media-Pool: list of imported files with basic metadata.
Emits file_added(path) and file_selected(path).
"""
import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QFileDialog,
)
from PyQt6.QtCore import pyqtSignal, Qt


class MediaPoolWidget(QWidget):
    file_added    = pyqtSignal(str)
    file_selected = pyqtSignal(str)

    _MEDIA_FILTER = (
        "Medien (*.mp4 *.mov *.mkv *.avi *.webm *.mp3 *.wav *.flac)"
        ";;Alle Dateien (*)"
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        title = QLabel("Media-Pool")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(title)

        self._list = QListWidget()
        self._list.itemSelectionChanged.connect(self._on_selection)
        layout.addWidget(self._list)

        btn = QPushButton("Importieren …")
        btn.clicked.connect(self._import)
        layout.addWidget(btn)

    # ------------------------------------------------------------------
    def _import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Medien importieren", "", self._MEDIA_FILTER
        )
        if path:
            self.add_file(path)
            self.file_added.emit(path)

    def add_file(self, path: str):
        """Add path if not already present."""
        for i in range(self._list.count()):
            if self._list.item(i).data(Qt.ItemDataRole.UserRole) == path:
                return
        item = QListWidgetItem(os.path.basename(path))
        item.setData(Qt.ItemDataRole.UserRole, path)
        item.setToolTip(path)
        self._list.addItem(item)

    def _on_selection(self):
        items = self._list.selectedItems()
        if items:
            path = items[0].data(Qt.ItemDataRole.UserRole)
            if path:
                self.file_selected.emit(path)
