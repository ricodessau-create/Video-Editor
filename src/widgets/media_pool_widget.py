from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QFileDialog,
    QLabel,
)
from PyQt6.QtCore import pyqtSignal, Qt


class MediaPoolWidget(QWidget):
    file_added = pyqtSignal(str)
    file_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        title = QLabel("Media-Pool")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(title)
        self.list_widget = QListWidget()
        self.list_widget.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.list_widget)
        add_btn = QPushButton("Importieren …")
        add_btn.clicked.connect(self._import_file)
        layout.addWidget(add_btn)

    def _import_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Medien importieren",
            "",
            "Medien (*.mp4 *.mov *.mkv *.avi *.mp3 *.wav *.flac);;Alle Dateien (*)",
        )
        if not path:
            return
        self.add_item(path)
        self.file_added.emit(path)

    def add_item(self, path: str):
        for i in range(self.list_widget.count()):
            if self.list_widget.item(i).data(Qt.ItemDataRole.UserRole) == path:
                return
        item = QListWidgetItem(path)
        item.setData(Qt.ItemDataRole.UserRole, path)
        self.list_widget.addItem(item)

    def _on_selection_changed(self):
        items = self.list_widget.selectedItems()
        if not items:
            return
        path = items[0].data(Qt.ItemDataRole.UserRole)
        if path:
            self.file_selected.emit(path)
