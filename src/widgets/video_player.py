from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QSlider, QLabel, QSizePolicy, QDoubleSpinBox,
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtCore import Qt, QUrl, pyqtSignal, QTimer
from PyQt6.QtGui import QFont


class VideoPlayerWidget(QWidget):
    position_changed = pyqtSignal(int)   # ms
    duration_changed = pyqtSignal(int)   # ms

    FRAME_MS = 1000 // 25   # ~40ms bei 25fps

    def __init__(self, parent=None):
        super().__init__(parent)
        self._in_point  = 0
        self._out_point = 0
        self._loop      = False
        self._setup_ui()
        self._setup_player()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(3)

        # Video-Anzeige
        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(260)
        self.video_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.video_widget.setStyleSheet("background:#000;")
        root.addWidget(self.video_widget)

        # In/Out Leiste
        inout = QHBoxLayout()
        self.in_label  = QLabel("In: --:--")
        self.out_label = QLabel("Out: --:--")
        self.in_label.setStyleSheet("color:#4a9;font-size:10px;padding:2px 6px")
        self.out_label.setStyleSheet("color:#e96;font-size:10px;padding:2px 6px")
        inout.addWidget(self.in_label)
        inout.addStretch()
        inout.addWidget(self.out_label)
        root.addLayout(inout)

        # Suchleiste
        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderMoved.connect(self._on_seek)
        root.addWidget(self.seek_slider)

        # Steuerleiste
        ctrl = QHBoxLayout()
        ctrl.setSpacing(4)

        for attr, txt, tip, fn in [
            ("btn_back",    "⏮",  "Zum Anfang",          self.go_to_start),
            ("btn_fbwd",    "⏪",  "Langsam (J)",          lambda: self.set_speed(0.5)),
            ("btn_prev",    "◀",  "Frame zurück (←)",    self.frame_back),
            ("btn_play",    "▶",  "Abspielen (Space)",    self.toggle_play),
            ("btn_next",    "▶▶", "Frame vor (→)",        self.frame_forward),
            ("btn_ffwd",    "⏩",  "Schnell (L)",          lambda: self.set_speed(2.0)),
            ("btn_stop",    "⏹",  "Stopp (K)",            self.stop_playback),
            ("btn_end",     "⏭",  "Zum Ende",             self.go_to_end),
        ]:
            btn = QPushButton(txt)
            btn.setFixedSize(32, 28)
            btn.setToolTip(tip)
            btn.clicked.connect(fn)
            setattr(self, attr, btn)
            ctrl.addWidget(btn)

        ctrl.addSpacing(8)

        self.btn_in  = QPushButton("I")
        self.btn_in.setFixedSize(26, 28)
        self.btn_in.setToolTip("In-Punkt setzen (I)")
        self.btn_in.clicked.connect(self.set_in_point)
        self.btn_in.setStyleSheet("color:#4a9;font-weight:bold")
        ctrl.addWidget(self.btn_in)

        self.btn_out = QPushButton("O")
        self.btn_out.setFixedSize(26, 28)
        self.btn_out.setToolTip("Out-Punkt setzen (O)")
        self.btn_out.clicked.connect(self.set_out_point)
        self.btn_out.setStyleSheet("color:#e96;font-weight:bold")
        ctrl.addWidget(self.btn_out)

        ctrl.addSpacing(8)
        ctrl.addWidget(QLabel("🔊"))

        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(80)
        self.vol_slider.setFixedWidth(80)
        self.vol_slider.setToolTip("Lautstärke")
        self.vol_slider.valueChanged.connect(lambda v: self.audio.setVolume(v / 100))
        ctrl.addWidget(self.vol_slider)

        ctrl.addSpacing(8)
        ctrl.addWidget(QLabel("×"))
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(0.1, 8.0)
        self.speed_spin.setSingleStep(0.25)
        self.speed_spin.setValue(1.0)
        self.speed_spin.setFixedWidth(64)
        self.speed_spin.setToolTip("Wiedergabegeschwindigkeit")
        self.speed_spin.valueChanged.connect(self._on_speed_spin)
        ctrl.addWidget(self.speed_spin)

        ctrl.addStretch()

        self.time_label = QLabel("00:00:00.000 / 00:00:00.000")
        self.time_label.setFont(QFont("Consolas", 9))
        self.time_label.setStyleSheet("color:#aaa")
        ctrl.addWidget(self.time_label)

        root.addLayout(ctrl)

    def _setup_player(self):
        self.player = QMediaPlayer()
        self.audio  = QAudioOutput()
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video_widget)
        self.audio.setVolume(0.8)
        self.player.positionChanged.connect(self._on_position)
        self.player.durationChanged.connect(self._on_duration)
        self.player.playbackStateChanged.connect(self._on_state)

    # ─────────────── öffentliche API ─────────────── #

    def load_video(self, path: str):
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()

    def toggle_play(self):
        st = self.player.playbackState()
        if st == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def stop_playback(self):
        self.player.stop()
        self.set_speed(1.0)

    def go_to_start(self):
        self.player.setPosition(self._in_point if self._in_point else 0)

    def go_to_end(self):
        e = self._out_point if self._out_point else self.player.duration()
        self.player.setPosition(e)

    def frame_back(self):
        self.player.setPosition(max(0, self.player.position() - self.FRAME_MS))

    def frame_forward(self):
        self.player.setPosition(min(self.player.duration(),
                                    self.player.position() + self.FRAME_MS))

    def set_speed(self, speed: float):
        self.player.setPlaybackRate(speed)
        self.speed_spin.blockSignals(True)
        self.speed_spin.setValue(speed)
        self.speed_spin.blockSignals(False)

    def set_in_point(self):
        self._in_point = self.player.position()
        self.in_label.setText(f"In: {self._fmt(self._in_point)}")

    def set_out_point(self):
        self._out_point = self.player.position()
        self.out_label.setText(f"Out: {self._fmt(self._out_point)}")

    def seek(self, ms: int):
        self.player.setPosition(ms)

    def get_position(self) -> int:
        return self.player.position()

    def get_in_out(self):
        return self._in_point / 1000.0, self._out_point / 1000.0

    # ─────────────── interne Slots ─────────────── #

    def _on_seek(self, v):
        self.player.setPosition(v)

    def _on_position(self, pos):
        self.seek_slider.setValue(pos)
        self.position_changed.emit(pos)
        self._update_time(pos)

        if self._loop and self._out_point > 0 and pos >= self._out_point:
            self.player.setPosition(self._in_point)

    def _on_duration(self, dur):
        self.seek_slider.setRange(0, dur)
        self.duration_changed.emit(dur)
        self._out_point = self._out_point or dur

    def _on_state(self, st):
        self.btn_play.setText(
            "⏸" if st == QMediaPlayer.PlaybackState.PlayingState else "▶")

    def _on_speed_spin(self, v):
        self.player.setPlaybackRate(v)

    @staticmethod
    def _fmt(ms: int) -> str:
        s = ms // 1000
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        ms_r = ms % 1000
        return f"{h:02d}:{m:02d}:{s:02d}.{ms_r:03d}"

    def _update_time(self, pos):
        self.time_label.setText(f"{self._fmt(pos)} / {self._fmt(self.player.duration())}")
