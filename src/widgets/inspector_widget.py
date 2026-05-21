from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QLabel,
    QDoubleSpinBox, QComboBox, QFrame, QScrollArea,
)
from PyQt6.QtCore import Qt

from core.models import Clip, TransitionType

_TR_LABELS = ["None", "Crossfade", "Dip to Black", "Dip to White"]
_TR_VALUES = [
    TransitionType.NONE, TransitionType.CROSSFADE,
    TransitionType.DIP_BLACK, TransitionType.DIP_WHITE,
]

_PANEL_BG   = "#111118"
_SECTION_BG = "#18181f"
_BORDER     = "#252530"

_SECTION_STYLE = (
    f"background: {_SECTION_BG};"
    "color: #505068;"
    "font-size: 9px;"
    "font-weight: bold;"
    "letter-spacing: 2px;"
    "padding: 5px 10px;"
    f"border-top: 1px solid {_BORDER};"
    f"border-bottom: 1px solid {_BORDER};"
)

_SPIN_STYLE = f"""
    QDoubleSpinBox {{
        background: #0e0e16; color: #bbb;
        border: 1px solid {_BORDER}; border-radius: 3px;
        padding: 3px 6px; font-size: 12px;
    }}
    QDoubleSpinBox:focus {{ border-color: #2a82da; color: #fff; }}
    QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
        background: #1a1a24; width: 16px;
    }}
"""

_COMBO_STYLE = f"""
    QComboBox {{
        background: #0e0e16; color: #bbb;
        border: 1px solid {_BORDER}; border-radius: 3px;
        padding: 3px 8px; font-size: 12px;
    }}
    QComboBox:focus {{ border-color: #2a82da; }}
    QComboBox::drop-down {{ border: none; width: 20px; }}
    QComboBox QAbstractItemView {{
        background: #12121a; color: #bbb;
        selection-background-color: #1e3a5f;
    }}
"""


def _section(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(_SECTION_STYLE)
    lbl.setFixedHeight(24)
    return lbl


def _row_lbl(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet("color: #505068; font-size: 11px;")
    lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return lbl


def _spin(lo: float, hi: float, step: float, default: float) -> QDoubleSpinBox:
    s = QDoubleSpinBox()
    s.setRange(lo, hi)
    s.setSingleStep(step)
    s.setValue(default)
    s.setDecimals(2)
    s.setStyleSheet(_SPIN_STYLE)
    return s


class InspectorWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._clip: Clip | None = None
        self.setStyleSheet(f"background: {_PANEL_BG};")
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        title = QLabel("INSPECTOR")
        title.setFixedHeight(30)
        title.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        title.setContentsMargins(12, 0, 0, 0)
        title.setStyleSheet(
            f"background: {_SECTION_BG}; color: #505068;"
            "font-size: 9px; font-weight: bold; letter-spacing: 2px;"
            f"border-bottom: 1px solid {_BORDER};"
        )
        outer.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(
            f"QScrollArea {{ border: none; background: {_PANEL_BG}; }}"
            "QScrollBar:vertical { background: #0e0e16; width: 6px; }"
            "QScrollBar::handle:vertical { background: #252535; border-radius: 3px; }"
        )

        content = QWidget()
        content.setStyleSheet(f"background: {_PANEL_BG};")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(_section("CLIP INFO"))
        info = QFormLayout()
        info.setContentsMargins(10, 8, 10, 8)
        info.setSpacing(6)
        info.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        def _info_lbl():
            l = QLabel("–")
            l.setStyleSheet("color: #888; font-size: 11px;")
            l.setWordWrap(True)
            return l

        self._lbl_source = _info_lbl()
        self._lbl_track  = _info_lbl()
        self._lbl_time   = _info_lbl()
        info.addRow(_row_lbl("File:"),  self._lbl_source)
        info.addRow(_row_lbl("Track:"), self._lbl_track)
        info.addRow(_row_lbl("Time:"),  self._lbl_time)
        layout.addLayout(info)

        layout.addWidget(_section("VIDEO EFFECTS"))
        fx = QFormLayout()
        fx.setContentsMargins(10, 8, 10, 8)
        fx.setSpacing(6)
        fx.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self._brightness = _spin(-1.0, 1.0, 0.05, 0.0)
        self._contrast   = _spin( 0.0, 3.0, 0.05, 1.0)
        self._saturation = _spin( 0.0, 3.0, 0.05, 1.0)
        self._gamma      = _spin( 0.1, 4.0, 0.05, 1.0)
        self._opacity    = _spin( 0.0, 1.0, 0.05, 1.0)
        fx.addRow(_row_lbl("Brightness:"), self._brightness)
        fx.addRow(_row_lbl("Contrast:"),   self._contrast)
        fx.addRow(_row_lbl("Saturation:"), self._saturation)
        fx.addRow(_row_lbl("Gamma:"),      self._gamma)
        fx.addRow(_row_lbl("Opacity:"),    self._opacity)
        layout.addLayout(fx)

        layout.addWidget(_section("SPEED / RETIME"))
        sp = QFormLayout()
        sp.setContentsMargins(10, 8, 10, 8)
        sp.setSpacing(6)
        sp.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self._speed = _spin(0.1, 4.0, 0.1, 1.0)
        sp.addRow(_row_lbl("Speed:"), self._speed)
        layout.addLayout(sp)

        layout.addWidget(_section("AUDIO"))
        au = QFormLayout()
        au.setContentsMargins(10, 8, 10, 8)
        au.setSpacing(6)
        au.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self._audio_gain = _spin(0.0, 4.0, 0.05, 1.0)
        au.addRow(_row_lbl("Gain:"), self._audio_gain)
        layout.addLayout(au)

        layout.addWidget(_section("TRANSITION"))
        tr = QFormLayout()
        tr.setContentsMargins(10, 8, 10, 8)
        tr.setSpacing(6)
        tr.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self._transition = QComboBox()
        self._transition.addItems(_TR_LABELS)
        self._transition.setStyleSheet(_COMBO_STYLE)
        tr.addRow(_row_lbl("Type:"), self._transition)
        layout.addLayout(tr)

        layout.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll)

        self._brightness.valueChanged.connect(lambda v: self._fx("brightness", v))
        self._contrast  .valueChanged.connect(lambda v: self._fx("contrast",   v))
        self._saturation.valueChanged.connect(lambda v: self._fx("saturation", v))
        self._gamma     .valueChanged.connect(lambda v: self._fx("gamma",      v))
        self._speed     .valueChanged.connect(lambda v: self._fx("speed",      v))
        self._opacity   .valueChanged.connect(lambda v: self._ca("opacity",    v))
        self._audio_gain.valueChanged.connect(lambda v: self._fx("audio_gain", v))
        self._transition.currentIndexChanged.connect(self._on_transition)

    def set_clip(self, clip: Clip | None):
        self._clip = clip
        self._refresh()

    def _refresh(self):
        c = self._clip
        if c is None:
            self._lbl_source.setText("–")
            self._lbl_track .setText("–")
            self._lbl_time  .setText("–")
            for spin, val in [
                (self._brightness, 0.0), (self._contrast, 1.0),
                (self._saturation, 1.0), (self._gamma,    1.0),
                (self._speed,      1.0), (self._opacity,  1.0),
                (self._audio_gain, 1.0),
            ]:
                self._ss(spin, val)
            self._sc(self._transition, 0)
            return

        kind = "V" if c.track_type.name == "VIDEO" else "A"
        self._lbl_source.setText(c.filename)
        self._lbl_track .setText(f"{kind}{c.track_index + 1}")
        self._lbl_time  .setText(
            f"{c.start_time_ms/1000:.2f}s  +  {c.duration_ms/1000:.2f}s"
        )
        fx = c.effects
        self._ss(self._brightness, fx.brightness)
        self._ss(self._contrast,   fx.contrast)
        self._ss(self._saturation, fx.saturation)
        self._ss(self._gamma,      fx.gamma)
        self._ss(self._speed,      fx.speed)
        self._ss(self._opacity,    c.opacity)
        self._ss(self._audio_gain, fx.audio_gain)
        idx = _TR_VALUES.index(c.transition) if c.transition in _TR_VALUES else 0
        self._sc(self._transition, idx)

    def _fx(self, attr: str, value: float):
        if self._clip:
            setattr(self._clip.effects, attr, value)

    def _ca(self, attr: str, value: float):
        if self._clip:
            setattr(self._clip, attr, value)

    def _on_transition(self, idx: int):
        if self._clip:
            self._clip.transition = _TR_VALUES[idx]

    @staticmethod
    def _ss(spin: QDoubleSpinBox, value: float):
        spin.blockSignals(True)
        spin.setValue(value)
        spin.blockSignals(False)

    @staticmethod
    def _sc(combo: QComboBox, idx: int):
        combo.blockSignals(True)
        combo.setCurrentIndex(idx)
        combo.blockSignals(False)
