from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFormLayout, QDoubleSpinBox
from PyQt6.QtCore import Qt

from core.timeline_model import Clip


class InspectorWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_clip: Clip | None = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)
        title = QLabel("Inspector")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(title)
        form = QFormLayout()
        self.lbl_source = QLabel("-")
        form.addRow("Quelle:", self.lbl_source)
        self.lbl_track = QLabel("-")
        form.addRow("Spur:", self.lbl_track)
        self.lbl_time = QLabel("-")
        form.addRow("Zeit:", self.lbl_time)
        self.opacity_spin = QDoubleSpinBox()
        self.opacity_spin.setRange(0.0, 1.0)
        self.opacity_spin.setSingleStep(0.05)
        self.opacity_spin.valueChanged.connect(self._on_opacity_changed)
        form.addRow("Opacity:", self.opacity_spin)
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(0.1, 4.0)
        self.speed_spin.setSingleStep(0.1)
        self.speed_spin.valueChanged.connect(self._on_speed_changed)
        form.addRow("Speed:", self.speed_spin)
        layout.addLayout(form)
        layout.addStretch()

    def set_clip(self, clip: Clip | None):
        self.current_clip = clip
        if clip is None:
            self.lbl_source.setText("-")
            self.lbl_track.setText("-")
            self.lbl_time.setText("-")
            self.opacity_spin.blockSignals(True)
            self.opacity_spin.setValue(1.0)
            self.opacity_spin.blockSignals(False)
            self.speed_spin.blockSignals(True)
            self.speed_spin.setValue(1.0)
            self.speed_spin.blockSignals(False)
            return
        self.lbl_source.setText(clip.source_path)
        self.lbl_track.setText(f"{clip.track_type.name} {clip.track_index + 1}")
        start_s = clip.start_time_ms / 1000
        dur_s = clip.duration_ms / 1000
        self.lbl_time.setText(f"{start_s:.2f}s / {dur_s:.2f}s")
        self.opacity_spin.blockSignals(True)
        self.opacity_spin.setValue(clip.opacity)
        self.opacity_spin.blockSignals(False)
        self.speed_spin.blockSignals(True)
        self.speed_spin.setValue(clip.speed)
        self.speed_spin.blockSignals(False)

    def _on_opacity_changed(self, value: float):
        if self.current_clip is None:
            return
        self.current_clip.opacity = float(value)

    def _on_speed_changed(self, value: float):
        if self.current_clip is None:
            return
        self.current_clip.speed = float(value)
