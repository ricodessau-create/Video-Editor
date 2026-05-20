"""
Export dialog: collects user settings and returns them as a plain dict.
No business logic — that lives in VideoProcessor.
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox,
    QComboBox, QLineEdit, QPushButton, QFileDialog, QDoubleSpinBox,
)
from PyQt6.QtCore import Qt

from core.models import ClipEffects, TransitionType

_FMT   = {0: "mp4",    1: "mkv",    2: "avi",     3: "webm"}
_QUAL  = {0: "high",   1: "medium", 2: "low"}
_TR    = {0: TransitionType.NONE, 1: TransitionType.CROSSFADE,
          2: TransitionType.DIP_BLACK, 3: TransitionType.DIP_WHITE}


class ExportDialog(QDialog):
    def __init__(self, parent, input_path: str):
        super().__init__(parent)
        self._input = input_path
        self.setWindowTitle("Exportieren")
        self.setMinimumWidth(520)
        self.setModal(True)
        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Output path
        grp_out = QGroupBox("Ausgabedatei")
        row = QHBoxLayout(grp_out)
        self._out_edit = QLineEdit()
        self._out_edit.setPlaceholderText("Speicherort wählen …")
        row.addWidget(self._out_edit)
        btn = QPushButton("Durchsuchen …")
        btn.clicked.connect(self._browse)
        row.addWidget(btn)
        layout.addWidget(grp_out)

        # Format & quality
        grp_fmt = QGroupBox("Format & Qualität")
        f = QFormLayout(grp_fmt)
        self._fmt_combo = QComboBox()
        self._fmt_combo.addItems(["MP4 (H.264)", "MKV (H.264)", "AVI", "WebM (VP9)"])
        f.addRow("Format:", self._fmt_combo)
        self._qual_combo = QComboBox()
        self._qual_combo.addItems(["Hoch", "Mittel (empfohlen)", "Niedrig"])
        self._qual_combo.setCurrentIndex(1)
        f.addRow("Qualität:", self._qual_combo)
        layout.addWidget(grp_fmt)

        # Transition
        grp_tr = QGroupBox("Transition")
        t = QFormLayout(grp_tr)
        self._tr_combo = QComboBox()
        self._tr_combo.addItems(["Kein", "Crossfade", "Dip to Black", "Dip to White"])
        t.addRow("Übergang:", self._tr_combo)
        layout.addWidget(grp_tr)

        # Effects
        grp_fx = QGroupBox("Effekte")
        fx = QFormLayout(grp_fx)

        def _spin(lo, hi, step, default):
            s = QDoubleSpinBox()
            s.setRange(lo, hi)
            s.setSingleStep(step)
            s.setValue(default)
            return s

        self._brightness = _spin(-1.0, 1.0, 0.05, 0.0)
        self._contrast   = _spin( 0.0, 3.0, 0.05, 1.0)
        self._saturation = _spin( 0.0, 3.0, 0.05, 1.0)
        self._gamma      = _spin( 0.1, 4.0, 0.05, 1.0)
        self._speed      = _spin( 0.1, 4.0, 0.10, 1.0)
        fx.addRow("Helligkeit:", self._brightness)
        fx.addRow("Kontrast:",   self._contrast)
        fx.addRow("Sättigung:",  self._saturation)
        fx.addRow("Gamma:",      self._gamma)
        fx.addRow("Geschwindigkeit:", self._speed)
        layout.addWidget(grp_fx)

        # Time range
        grp_t = QGroupBox("Zeitbereich (leer = gesamtes Video)")
        tf = QFormLayout(grp_t)
        self._start = QDoubleSpinBox()
        self._start.setRange(0, 999_999)
        self._start.setSuffix(" s")
        self._start.setDecimals(2)
        tf.addRow("Start:", self._start)
        self._end = QDoubleSpinBox()
        self._end.setRange(0, 999_999)
        self._end.setSuffix(" s")
        self._end.setDecimals(2)
        tf.addRow("Ende:", self._end)
        layout.addWidget(grp_t)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel = QPushButton("Abbrechen")
        cancel.clicked.connect(self.reject)
        btn_row.addWidget(cancel)
        ok = QPushButton("  Exportieren  ")
        ok.setDefault(True)
        ok.setStyleSheet(
            "background-color:#2a82da;color:#fff;"
            "font-weight:bold;padding:6px 18px;border-radius:4px;"
        )
        ok.clicked.connect(self.accept)
        btn_row.addWidget(ok)
        layout.addLayout(btn_row)

    # ------------------------------------------------------------------
    def _browse(self):
        ext  = _FMT.get(self._fmt_combo.currentIndex(), "mp4")
        path, _ = QFileDialog.getSaveFileName(
            self, "Speicherort", f"export.{ext}",
            f"Videodatei (*.{ext});;Alle Dateien (*)"
        )
        if path:
            self._out_edit.setText(path)

    def get_settings(self) -> dict:
        return {
            "output_path": self._out_edit.text().strip(),
            "fmt":         _FMT .get(self._fmt_combo .currentIndex(), "mp4"),
            "quality":     _QUAL.get(self._qual_combo.currentIndex(), "medium"),
            "transition":  _TR  .get(self._tr_combo  .currentIndex(), TransitionType.NONE),
            "start_time":  self._start.value() or None,
            "end_time":    self._end  .value() or None,
            "effects": ClipEffects(
                brightness = self._brightness.value(),
                contrast   = self._contrast  .value(),
                saturation = self._saturation.value(),
                gamma      = self._gamma     .value(),
                speed      = self._speed     .value(),
            ),
        }
