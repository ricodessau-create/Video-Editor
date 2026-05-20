"""
Inspector panel: shows and edits per-clip properties.
Writes directly into the Clip dataclass — no signals needed for now.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout,
    QLabel, QDoubleSpinBox, QComboBox,
)
from PyQt6.QtCore import Qt

from core.models import Clip, ClipEffects, TransitionType

_TR_LABELS = ["Kein", "Crossfade", "Dip to Black", "Dip to White"]
_TR_VALUES = [TransitionType.NONE, TransitionType.CROSSFADE,
              TransitionType.DIP_BLACK, TransitionType.DIP_WHITE]


class InspectorWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._clip: Clip | None = None
        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        title = QLabel("Inspector")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(title)

        form = QFormLayout()

        self._lbl_source = QLabel("-")
        self._lbl_source.setWordWrap(True)
        form.addRow("Quelle:", self._lbl_source)

        self._lbl_track = QLabel("-")
        form.addRow("Spur:", self._lbl_track)

        self._lbl_time = QLabel("-")
        form.addRow("Zeit:", self._lbl_time)

        # --- Effect spinboxes ---
        def _spin(lo, hi, step, default) -> QDoubleSpinBox:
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
        self._opacity    = _spin( 0.0, 1.0, 0.05, 1.0)

        form.addRow("Helligkeit:", self._brightness)
        form.addRow("Kontrast:",   self._contrast)
        form.addRow("Sättigung:",  self._saturation)
        form.addRow("Gamma:",      self._gamma)
        form.addRow("Speed:",      self._speed)
        form.addRow("Opacity:",    self._opacity)

        self._transition = QComboBox()
        self._transition.addItems(_TR_LABELS)
        form.addRow("Transition:", self._transition)

        layout.addLayout(form)
        layout.addStretch()

        # Connect after building (avoids spurious writes during init)
        self._brightness.valueChanged.connect(lambda v: self._write("brightness", v))
        self._contrast  .valueChanged.connect(lambda v: self._write("contrast",   v))
        self._saturation.valueChanged.connect(lambda v: self._write("saturation", v))
        self._gamma     .valueChanged.connect(lambda v: self._write("gamma",      v))
        self._speed     .valueChanged.connect(lambda v: self._write("speed",      v))
        self._opacity   .valueChanged.connect(lambda v: self._write_clip("opacity", v))
        self._transition.currentIndexChanged.connect(self._write_transition)

    # ------------------------------------------------------------------
    def set_clip(self, clip: Clip | None):
        self._clip = clip
        self._refresh()

    def _refresh(self):
        clip = self._clip
        if clip is None:
            self._lbl_source.setText("-")
            self._lbl_track.setText("-")
            self._lbl_time.setText("-")
            self._set_spin(self._brightness, 0.0)
            self._set_spin(self._contrast,   1.0)
            self._set_spin(self._saturation, 1.0)
            self._set_spin(self._gamma,      1.0)
            self._set_spin(self._speed,      1.0)
            self._set_spin(self._opacity,    1.0)
            self._set_combo(self._transition, 0)
            return

        self._lbl_source.setText(clip.filename)
        self._lbl_track.setText(
            f"{'V' if clip.track_type.name == 'VIDEO' else 'A'}{clip.track_index + 1}"
        )
        self._lbl_time.setText(
            f"{clip.start_time_ms/1000:.2f}s  dur {clip.duration_ms/1000:.2f}s"
        )
        fx = clip.effects
        self._set_spin(self._brightness, fx.brightness)
        self._set_spin(self._contrast,   fx.contrast)
        self._set_spin(self._saturation, fx.saturation)
        self._set_spin(self._gamma,      fx.gamma)
        self._set_spin(self._speed,      fx.speed)
        self._set_spin(self._opacity,    clip.opacity)
        self._set_combo(
            self._transition,
            _TR_VALUES.index(clip.transition) if clip.transition in _TR_VALUES else 0
        )

    # ------------------------------------------------------------------
    def _write(self, attr: str, value: float):
        if self._clip:
            setattr(self._clip.effects, attr, value)

    def _write_clip(self, attr: str, value: float):
        if self._clip:
            setattr(self._clip, attr, value)

    def _write_transition(self, idx: int):
        if self._clip:
            self._clip.transition = _TR_VALUES[idx]

    # ------------------------------------------------------------------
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
