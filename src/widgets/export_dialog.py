from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QLabel, QComboBox, QLineEdit,
    QPushButton, QFileDialog, QDoubleSpinBox,
)
from PyQt6.QtCore import Qt


FORMAT_EXT  = {0: "mp4", 1: "mkv", 2: "avi", 3: "webm"}
QUALITY_MAP = {0: "hoch", 1: "mittel", 2: "niedrig"}


class ExportDialog(QDialog):
    def __init__(self, parent, input_path: str, cut_points: list[int]):
        super().__init__(parent)
        self.input_path = input_path
        self.cut_points = cut_points
        self.setWindowTitle("Video exportieren")
        self.setMinimumWidth(520)
        self.setModal(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Ausgabedatei ---------------------------------------------------
        grp_out = QGroupBox("Ausgabedatei")
        row = QHBoxLayout(grp_out)
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("Speicherort wählen …")
        row.addWidget(self.output_edit)
        btn_browse = QPushButton("Durchsuchen …")
        btn_browse.clicked.connect(self._browse)
        row.addWidget(btn_browse)
        layout.addWidget(grp_out)

        # Format & Qualität ----------------------------------------------
        grp_fmt = QGroupBox("Formateinstellungen")
        form = QFormLayout(grp_fmt)

        self.format_combo = QComboBox()
        self.format_combo.addItems(["MP4 (H.264)", "MKV (H.264)", "AVI", "WebM (VP9)"])
        form.addRow("Format:", self.format_combo)

        self.quality_combo = QComboBox()
        self.quality_combo.addItems([
            "Hoch   (große Datei, beste Qualität)",
            "Mittel (empfohlen)",
            "Niedrig (kleine Datei)",
        ])
        self.quality_combo.setCurrentIndex(1)
        form.addRow("Qualität:", self.quality_combo)

        layout.addWidget(grp_fmt)

        # Zeitbereich (optional) ----------------------------------------
        grp_time = QGroupBox("Zeitbereich (optional — leer lassen für gesamtes Video)")
        tform = QFormLayout(grp_time)

        self.start_spin = QDoubleSpinBox()
        self.start_spin.setRange(0, 999_999)
        self.start_spin.setSuffix(" s")
        self.start_spin.setDecimals(2)
        tform.addRow("Startzeit:", self.start_spin)

        self.end_spin = QDoubleSpinBox()
        self.end_spin.setRange(0, 999_999)
        self.end_spin.setSuffix(" s")
        self.end_spin.setDecimals(2)
        tform.addRow("Endzeit:", self.end_spin)

        if self.cut_points:
            erste = self.cut_points[0] / 1000
            self.end_spin.setValue(erste)

        layout.addWidget(grp_time)

        # Buttons --------------------------------------------------------
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        abbrechen = QPushButton("Abbrechen")
        abbrechen.clicked.connect(self.reject)
        btn_row.addWidget(abbrechen)

        export_btn = QPushButton("  Exportieren  ")
        export_btn.setDefault(True)
        export_btn.setStyleSheet(
            "background-color: #2a82da; color: #fff; "
            "font-weight: bold; padding: 6px 18px; border-radius: 4px;"
        )
        export_btn.clicked.connect(self.accept)
        btn_row.addWidget(export_btn)
        layout.addLayout(btn_row)

    def _browse(self):
        ext = FORMAT_EXT.get(self.format_combo.currentIndex(), "mp4")
        path, _ = QFileDialog.getSaveFileName(
            self, "Speicherort wählen", f"export.{ext}",
            f"Videodatei (*.{ext});;Alle Dateien (*)"
        )
        if path:
            self.output_edit.setText(path)

    def get_settings(self) -> dict:
        start = self.start_spin.value() or None
        end   = self.end_spin.value()   or None
        return {
            "output_path": self.output_edit.text().strip(),
            "format":      FORMAT_EXT.get(self.format_combo.currentIndex(), "mp4"),
            "quality":     QUALITY_MAP.get(self.quality_combo.currentIndex(), "mittel"),
            "start_time":  start,
            "end_time":    end,
        }
