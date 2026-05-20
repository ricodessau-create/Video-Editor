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

_SECTION_STYLE = (
    "background: #1e1e28;"
    "color: #666;"
    "font-size: 9px;"
    "font-weight: bold;"
    "letter-spacing: 1.5px;"
    "padding: 4px 8px;"
    "border-top: 1px solid #2a2a38;"
    "border-bottom: 1px solid #2a2a38;"
)

_SPIN_STYLE = """
    QDoubleSpinBox {
        background: #16161e; color: #ccc;
        border: 1px solid #2a2a3a; border-radius: 3px;
        padding: 2px 6px; font-size: 12px;
    }
    QDoubleSpinBox:focus { border-color: #2a82da; }
    QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
        background: #22222e; width: 16px;
    }
"""

_COMBO_STYLE = """
    QComboBox {
        background: #16161e; color: #ccc;
        border: 1px solid #2a2a3a; border-radius: 3px;
        padding: 3px 6px; font-size: 12px;
    }
    QComboBox:focus { border-color: #2a82da; }
    QComboBox::drop-down { border: none; width: 20px; }
    QComboBox QAbstractItemView {
        background: #1a1a24; color: #ccc;
        selection-background-color: #1e3a5f;
    }
"""


def _section(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(_SECTION_STYLE)
    lbl.setFixedHeight(22)
    return lbl


def _row_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet("color: #666; font-size: 11px;")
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
        self.setStyleSheet("background: #1a1a22;")
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        title = QLabel("INSPECTOR")
        title.setFixedHeight(28)
        title.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        title.setContentsMargins(10, 0, 0, 0)
        title.setStyleSheet(
            "background: #1e1e26; color: #666;"
            "font-size: 10px; font-weight: bold; letter-spacing: 1.5px;"
            "border-bottom: 1px solid #2a2a35;"
        )
        outer.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { border: none; background: #1a1a22; }")

        content = QWidget()
        content.setStyleSheet("background: #1a1a22;")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(_section("CLIP INFO"))
        info_form = QFormLayout()
        info_form.setContentsMargins(10, 6, 10, 6)
        info_form.setSpacing(5)
        info_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        def _lbl():
            l = QLabel("–")
            l.setStyleSheet("color: #aaa; font-size: 11px;")
            l.setWordWrap(True)
            return l

        self._lbl_source = _lbl()
        self._lbl_track  = _lbl()
        self._lbl_time   = _lbl()
        info_form.addRow(_row_label("File:"),  self._lbl_source)
        info_form.addRow(_row_label("Track:"), self._lbl_track)
        info_form.addRow(_row_label("Time:"),  self._lbl_time)
        layout.addLayout(info_form)

        layout.addWidget(_section("VIDEO EFFECTS"))
        fx_form = QFormLayout()
        fx_form.setContentsMargins(10, 6, 10, 6)
        fx_form.setSpacing(5)
        fx_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._brightness = _spin(-1.0, 1.0, 0.05, 0.0)
        self._contrast   = _spin( 0.0, 3.0, 0.05, 1.0)
        self._saturation = _spin( 0.0, 3.0, 0.05, 1.0)
        self._gamma      = _spin( 0.1, 4.0, 0.05, 1.0)
        self._opacity    = _spin( 0.0, 1.0, 0.05, 1.0)

        fx_form.addRow(_row_label("Brightness:"), self._brightness)
        fx_form.addRow(_row_label("Contrast:"),   self._contrast)
        fx_form.addRow(_row_label("Saturation:"), self._saturation)
        fx_form.addRow(_row_label("Gamma:"),      self._gamma)
        fx_form.addRow(_row_label("Opacity:"),    self._opacity)
        layout.addLayout(fx_form)

        layout.addWidget(_section("SPEED / RETIME"))
        sp_form = QFormLayout()
        sp_form.setContentsMargins(10, 6, 10, 6)
        sp_form.setSpacing(5)
        sp_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self._speed = _spin(0.1, 4.0, 0.1, 1.0)
        sp_form.addRow(_row_label("Speed:"), self._speed)
        layout.addLayout(sp_form)

        layout.addWidget(_section("TRANSITION"))
        tr_form = QFormLayout()
        tr_form.setContentsMargins(10, 6, 10, 6)
        tr_form.setSpacing(5)
        tr_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self._transition = QComboBox()
        self._transition.addItems(_TR_LABELS)
        self._transition.setStyleSheet(_COMBO_STYLE)
        tr_form.addRow(_row_label("Type:"), self._transition)
        layout.addLayout(tr_form)

        layout.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll)

        self._brightness.valueChanged.connect(lambda v: self._fx("brightness", v))
        self._contrast  .valueChanged.connect(lambda v: self._fx("contrast",   v))
        self._saturation.valueChanged.connect(lambda v: self._fx("saturation", v))
        self._gamma     .valueChanged.connect(lambda v: self._fx("gamma",      v))
        self._speed     .valueChanged.connect(lambda v: self._fx("speed",      v))
        self._opacity   .valueChanged.connect(lambda v: self._ca("opacity",    v))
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
            self._set_spin(self._brightness, 0.0)
            self._set_spin(self._contrast,   1.0)
            self._set_spin(self._saturation, 1.0)
            self._set_spin(self._gamma,      1.0)
            self._set_spin(self._speed,      1.0)
            self._set_spin(self._opacity,    1.0)
            self._set_combo(self._transition, 0)
            return

        kind = "V" if c.track_type.name == "VIDEO" else "A"
        self._lbl_source.setText(c.filename)
        self._lbl_track .setText(f"{kind}{c.track_index + 1}")
        self._lbl_time  .setText(
            f"{c.start_time_ms/1000:.2f}s  +  {c.duration_ms/1000:.2f}s"
        )
        fx = c.effects
        self._set_spin(self._brightness, fx.brightness)
        self._set_spin(self._contrast,   fx.contrast)
        self._set_spin(self._saturation, fx.saturation)
        self._set_spin(self._gamma,      fx.gamma)
        self._set_spin(self._speed,      fx.speed)
        self._set_spin(self._opacity,    c.opacity)
        idx = _TR_VALUES.index(c.transition) if c.transition in _TR_VALUES else 0
        self._set_combo(self._transition, idx)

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
    def _set_spin(spin: QDoubleSpinBox, value: float):
        spin.blockSignals(True)
        spin.setValue(value)
        spin.blockSignals(False)

    @staticmethod
    def _set_combo(combo: QComboBox, idx: int):
        combo.blockSignals(True)
        combo.setCurrentIndex(idx)
        combo.blockSignals(False)
