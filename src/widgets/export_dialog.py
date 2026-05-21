from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QComboBox, QLineEdit, QPushButton,
    QFileDialog, QDoubleSpinBox, QSpinBox, QLabel, QCheckBox,
)
from PyQt6.QtCore import Qt

from core.models import ClipEffects, TransitionType

_FMT  = {0: "mp4",  1: "mkv",  2: "avi",  3: "webm"}
_QUAL = {0: "high", 1: "medium", 2: "low"}
_TR   = {
    0: TransitionType.NONE,      1: TransitionType.CROSSFADE,
    2: TransitionType.DIP_BLACK, 3: TransitionType.DIP_WHITE,
}

_PRESETS = {
    "Custom":         dict(width=None, height=None, fps=None,  bitrate=None),
    "YouTube 1080p":  dict(width=1920, height=1080, fps=30,   bitrate=8000),
    "YouTube 4K":     dict(width=3840, height=2160, fps=30,   bitrate=35000),
    "TikTok":         dict(width=1080, height=1920, fps=30,   bitrate=6000),
    "Instagram Reel": dict(width=1080, height=1920, fps=30,   bitrate=5000),
    "Twitter/X":      dict(width=1280, height=720,  fps=30,   bitrate=5000),
    "ProRes HQ":      dict(width=None, height=None, fps=None,  bitrate=100000),
}

_STYLE = """
    QDialog { background: #0f0f16; }
    QGroupBox {
        color: #505068; font-size: 9px; font-weight: bold;
        letter-spacing: 2px; border: 1px solid #252530;
        border-radius: 4px; margin-top: 10px; padding-top: 8px;
    }
    QGroupBox::title {
        subcontrol-origin: margin; subcontrol-position: top left;
        left: 10px; padding: 0 4px; background: #0f0f16;
    }
    QLabel { color: #808090; font-size: 11px; }
    QLineEdit {
        background: #0c0c14; color: #ccc;
        border: 1px solid #252530; border-radius: 3px;
        padding: 5px 8px; font-size: 12px;
    }
    QLineEdit:focus { border-color: #2a82da; }
    QComboBox {
        background: #0c0c14; color: #ccc;
        border: 1px solid #252530; border-radius: 3px;
        padding: 4px 8px; font-size: 12px;
    }
    QComboBox QAbstractItemView {
        background: #12121a; color: #ccc;
        selection-background-color: #1e3a5f;
    }
    QDoubleSpinBox, QSpinBox {
        background: #0c0c14; color: #ccc;
        border: 1px solid #252530; border-radius: 3px;
        padding: 4px 6px; font-size: 12px;
    }
    QDoubleSpinBox:focus, QSpinBox:focus { border-color: #2a82da; }
    QCheckBox { color: #808090; font-size: 11px; }
    QCheckBox::indicator {
        width: 14px; height: 14px;
        background: #0c0c14; border: 1px solid #252530; border-radius: 2px;
    }
    QCheckBox::indicator:checked { background: #2a82da; border-color: #2a82da; }
"""


class ExportDialog(QDialog):
    def __init__(self, parent, input_path: str):
        super().__init__(parent)
        self._input = input_path
        self.setWindowTitle("Render — VectorCut Studio")
        self.setMinimumWidth(520)
        self.setModal(True)
        self.setStyleSheet(_STYLE)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(16, 16, 16, 16)

        hdr = QLabel("RENDER SETTINGS")
        hdr.setStyleSheet(
            "color: #3a92ea; font-size: 12px; font-weight: bold;"
            "letter-spacing: 2px; padding-bottom: 2px;"
        )
        layout.addWidget(hdr)

        grp_out = QGroupBox("OUTPUT")
        row_out = QHBoxLayout(grp_out)
        row_out.setContentsMargins(10, 6, 10, 10)
        self._out = QLineEdit()
        self._out.setPlaceholderText("Choose output path...")
        row_out.addWidget(self._out)
        btn_browse = QPushButton("Browse")
        btn_browse.setFixedWidth(70)
        btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_browse.setStyleSheet(
            "background:#1a3258; color:#3a92ea; border:1px solid #204080;"
            "border-radius:3px; padding:5px; font-size:12px;"
        )
        btn_browse.clicked.connect(self._browse)
        row_out.addWidget(btn_browse)
        layout.addWidget(grp_out)

        grp_preset = QGroupBox("PRESET")
        p_layout = QFormLayout(grp_preset)
        p_layout.setContentsMargins(10, 6, 10, 10)
        p_layout.setSpacing(6)
        self._preset = QComboBox()
        self._preset.addItems(list(_PRESETS.keys()))
        self._preset.currentTextChanged.connect(self._apply_preset)
        p_layout.addRow("Preset:", self._preset)
        layout.addWidget(grp_preset)

        grp_fmt = QGroupBox("FORMAT & QUALITY")
        f = QFormLayout(grp_fmt)
        f.setContentsMargins(10, 6, 10, 10)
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

        self._fps_spin = QSpinBox()
        self._fps_spin.setRange(1, 120)
        self._fps_spin.setValue(30)
        self._fps_spin.setSuffix(" fps")
        f.addRow("Frame Rate:", self._fps_spin)

        res_row = QHBoxLayout()
        self._width_spin = QSpinBox()
        self._width_spin.setRange(0, 7680)
        self._width_spin.setValue(1920)
        self._width_spin.setSuffix(" px")
        self._height_spin = QSpinBox()
        self._height_spin.setRange(0, 4320)
        self._height_spin.setValue(1080)
        self._height_spin.setSuffix(" px")
        res_row.addWidget(self._width_spin)
        res_row.addWidget(QLabel("×"))
        res_row.addWidget(self._height_spin)
        f.addRow("Resolution:", res_row)

        self._bitrate_spin = QSpinBox()
        self._bitrate_spin.setRange(0, 200000)
        self._bitrate_spin.setValue(8000)
        self._bitrate_spin.setSuffix(" kbps")
        f.addRow("Bitrate:", self._bitrate_spin)
        layout.addWidget(grp_fmt)

        grp_tr = QGroupBox("TRANSITION")
        t = QFormLayout(grp_tr)
        t.setContentsMargins(10, 6, 10, 10)
        self._tr = QComboBox()
        self._tr.addItems(["None", "Crossfade", "Dip to Black", "Dip to White"])
        t.addRow("Type:", self._tr)
        layout.addWidget(grp_tr)

        grp_fx = QGroupBox("COLOR & EFFECTS")
        fx = QFormLayout(grp_fx)
        fx.setContentsMargins(10, 6, 10, 10)
        fx.setSpacing(5)

        def _dspin(lo, hi, step, default):
            s = QDoubleSpinBox()
            s.setRange(lo, hi)
            s.setSingleStep(step)
            s.setValue(default)
            s.setDecimals(2)
            return s

        self._brightness = _dspin(-1.0, 1.0, 0.05,  0.0)
        self._contrast   = _dspin( 0.0, 3.0, 0.05,  1.0)
        self._saturation = _dspin( 0.0, 3.0, 0.05,  1.0)
        self._gamma      = _dspin( 0.1, 4.0, 0.05,  1.0)
        self._speed      = _dspin( 0.1, 4.0, 0.10,  1.0)
        fx.addRow("Brightness:", self._brightness)
        fx.addRow("Contrast:",   self._contrast)
        fx.addRow("Saturation:", self._saturation)
        fx.addRow("Gamma:",      self._gamma)
        fx.addRow("Speed:",      self._speed)
        layout.addWidget(grp_fx)

        grp_t = QGroupBox("TIME RANGE  (0 = full video)")
        tf = QFormLayout(grp_t)
        tf.setContentsMargins(10, 6, 10, 10)
        tf.setSpacing(5)
        self._start = _dspin(0, 999_999, 1.0, 0.0)
        self._start.setSuffix(" s")
        self._end   = _dspin(0, 999_999, 1.0, 0.0)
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
            "background:#1a1a24; color:#666; border:1px solid #252530;"
            "border-radius:3px; padding:7px; font-size:12px;"
        )
        cancel.clicked.connect(self.reject)
        btn_row.addWidget(cancel)

        ok = QPushButton("  Render Now  ")
        ok.setDefault(True)
        ok.setCursor(Qt.CursorShape.PointingHandCursor)
        ok.setStyleSheet(
            "background:#2070c8; color:#fff; border:none;"
            "border-radius:3px; padding:7px 20px;"
            "font-size:13px; font-weight:bold;"
        )
        ok.clicked.connect(self.accept)
        btn_row.addWidget(ok)
        layout.addLayout(btn_row)

    def _apply_preset(self, name: str):
        p = _PRESETS.get(name, {})
        if p.get("width"):
            self._width_spin.setValue(p["width"])
        if p.get("height"):
            self._height_spin.setValue(p["height"])
        if p.get("fps"):
            self._fps_spin.setValue(p["fps"])
        if p.get("bitrate"):
            self._bitrate_spin.setValue(p["bitrate"])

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
        w     = self._width_spin .value() or None
        h     = self._height_spin.value() or None
        br    = self._bitrate_spin.value() or None
        return {
            "output_path":  self._out.text().strip(),
            "fmt":          _FMT .get(self._fmt .currentIndex(), "mp4"),
            "quality":      _QUAL.get(self._qual.currentIndex(), "medium"),
            "transition":   _TR  .get(self._tr  .currentIndex(), TransitionType.NONE),
            "start_time":   start,
            "end_time":     end,
            "fps":          self._fps_spin.value(),
            "width":        w,
            "height":       h,
            "bitrate_kbps": br,
            "effects": ClipEffects(
                brightness = self._brightness.value(),
                contrast   = self._contrast  .value(),
                saturation = self._saturation.value(),
                gamma      = self._gamma     .value(),
                speed      = self._speed     .value(),
            ),
        }
