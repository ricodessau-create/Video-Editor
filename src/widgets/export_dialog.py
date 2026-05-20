from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QComboBox, QLineEdit, QPushButton,
    QFileDialog, QDoubleSpinBox, QLabel,
)
from PyQt6.QtCore import Qt

from core.models import ClipEffects, TransitionType

_FMT  = {0: "mp4",    1: "mkv",  2: "avi",   3: "webm"}
_QUAL = {0: "high",   1: "medium", 2: "low"}
_TR   = {
    0: TransitionType.NONE,      1: TransitionType.CROSSFADE,
    2: TransitionType.DIP_BLACK, 3: TransitionType.DIP_WHITE,
}

_STYLE = """
    QDialog { background: #16161e; }
    QGroupBox {
        color: #666; font-size: 10px; font-weight: bold;
        letter-spacing: 1px; border: 1px solid #2a2a38;
        border-radius: 4px; margin-top: 8px; padding-top: 6px;
    }
    QGroupBox::title {
        subcontrol-origin: margin; subcontrol-position: top left;
        left: 10px; padding: 0 4px; background: #16161e;
    }
    QLabel { color: #888; font-size: 11px; }
    QLineEdit {
        background: #1a1a24; color: #ccc;
        border: 1px solid #2a2a3a; border-radius: 3px;
        padding: 4px 8px; font-size: 12px;
    }
    QLineEdit:focus { border-color: #2a82da; }
    QComboBox {
        background: #1a1a24; color: #ccc;
        border: 1px solid #2a2a3a; border-radius: 3px;
        padding: 3px 8px; font-size: 12px;
    }
    QComboBox QAbstractItemView {
        background: #1a1a24; color: #ccc;
        selection-background-color: #1e3a5f;
    }
    QDoubleSpinBox {
        background: #1a1a24; color: #ccc;
        border: 1px solid #2a2a3a; border-radius: 3px;
        padding: 3px 6px; font-size: 12px;
    }
    QDoubleSpinBox:focus { border-color: #2a82da; }
"""


class ExportDialog(QDialog):
    def __init__(self, parent, input_path: str):
        super().__init__(parent)
        self._input = input_path
        self.setWindowTitle("Export — VectorCut Studio")
        self.setMinimumWidth(500)
        self.setModal(True)
        self.setStyleSheet(_STYLE)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 16)

        title = QLabel("RENDER SETTINGS")
        title.setStyleSheet(
            "color: #4da6ff; font-size: 13px; font-weight: bold;"
            "letter-spacing: 2px; padding-bottom: 4px;"
        )
        layout.addWidget(title)

        grp_out = QGroupBox("OUTPUT")
        row = QHBoxLayout(grp_out)
        row.setContentsMargins(8, 4, 8, 8)
        self._out = QLineEdit()
        self._out.setPlaceholderText("Choose output path...")
        row.addWidget(self._out)
        btn = QPushButton("Browse")
        btn.setFixedWidth(70)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            "background:#1e3a5f; color:#4da6ff; border:1px solid #2a5090;"
            "border-radius:3px; padding:4px; font-size:12px;"
        )
        btn.clicked.connect(self._browse)
        row.addWidget(btn)
        layout.addWidget(grp_out)

        grp_fmt = QGroupBox("FORMAT & QUALITY")
        f = QFormLayout(grp_fmt)
        f.setContentsMargins(8, 4, 8, 8)
        f.setSpacing(6)
        self._fmt = QComboBox()
        self._fmt.addItems(["MP4 (H.264)", "MKV (H.264)", "AVI", "WebM (VP9)"])
        f.addRow("Format:", self._fmt)
        self._qual = QComboBox()
        self._qual.addItems([
            "High — Best Quality",
            "Medium — Recommended",
            "Low — Smallest File",
        ])
        self._qual.setCurrentIndex(1)
        f.addRow("Quality:", self._qual)
        layout.addWidget(grp_fmt)

        grp_tr = QGroupBox("TRANSITION")
        t = QFormLayout(grp_tr)
        t.setContentsMargins(8, 4, 8, 8)
        self._tr = QComboBox()
        self._tr.addItems(["None", "Crossfade", "Dip to Black", "Dip to White"])
        t.addRow("Type:", self._tr)
        layout.addWidget(grp_tr)

        grp_fx = QGroupBox("COLOR & EFFECTS")
        fx = QFormLayout(grp_fx)
        fx.setContentsMargins(8, 4, 8, 8)
        fx.setSpacing(5)

        def _spin(lo, hi, step, default):
            s = QDoubleSpinBox()
            s.setRange(lo, hi)
            s.setSingleStep(step)
            s.setValue(default)
            s.setDecimals(2)
            return s

        self._brightness = _spin(-1.0, 1.0, 0.05,  0.0)
        self._contrast   = _spin( 0.0, 3.0, 0.05,  1.0)
        self._saturation = _spin( 0.0, 3.0, 0.05,  1.0)
        self._gamma      = _spin( 0.1, 4.0, 0.05,  1.0)
        self._speed      = _spin( 0.1, 4.0, 0.10,  1.0)
        fx.addRow("Brightness:", self._brightness)
        fx.addRow("Contrast:",   self._contrast)
        fx.addRow("Saturation:", self._saturation)
        fx.addRow("Gamma:",      self._gamma)
        fx.addRow("Speed:",      self._speed)
        layout.addWidget(grp_fx)

        grp_t = QGroupBox("TIME RANGE  (leave at 0 for full video)")
        tf = QFormLayout(grp_t)
        tf.setContentsMargins(8, 4, 8, 8)
        tf.setSpacing(5)
        self._start = _spin(0, 999_999, 1.0, 0.0)
        self._start.setSuffix(" s")
        self._end   = _spin(0, 999_999, 1.0, 0.0)
        self._end.setSuffix(" s")
        tf.addRow("Start:", self._start)
        tf.addRow("End:",   self._end)
        layout.addWidget(grp_t)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel = QPushButton("Cancel")
        cancel.setFixedWidth(80)
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.setStyleSheet(
            "background:#22222e; color:#888; border:1px solid #2a2a3a;"
            "border-radius:3px; padding:6px; font-size:12px;"
        )
        cancel.clicked.connect(self.reject)
        btn_row.addWidget(cancel)

        ok = QPushButton("  Render Now  ")
        ok.setDefault(True)
        ok.setCursor(Qt.CursorShape.PointingHandCursor)
        ok.setStyleSheet(
            "background:#2a82da; color:#fff; border:none;"
            "border-radius:3px; padding:6px 18px;"
            "font-size:13px; font-weight:bold;"
        )
        ok.clicked.connect(self.accept)
        btn_row.addWidget(ok)
        layout.addLayout(btn_row)

    def _browse(self):
        ext  = _FMT.get(self._fmt.currentIndex(), "mp4")
        path, _ = QFileDialog.getSaveFileName(
            self, "Choose Output", f"export.{ext}",
            f"Video File (*.{ext});;All Files (*)"
        )
        if path:
            self._out.setText(path)

    def get_settings(self) -> dict:
        start = self._start.value() or None
        end   = self._end  .value() or None
        return {
            "output_path": self._out.text().strip(),
            "fmt":         _FMT .get(self._fmt .currentIndex(), "mp4"),
            "quality":     _QUAL.get(self._qual.currentIndex(), "medium"),
            "transition":  _TR  .get(self._tr  .currentIndex(), TransitionType.NONE),
            "start_time":  start,
            "end_time":    end,
            "effects": ClipEffects(
                brightness = self._brightness.value(),
                contrast   = self._contrast  .value(),
                saturation = self._saturation.value(),
                gamma      = self._gamma     .value(),
                speed      = self._speed     .value(),
            ),
        }
