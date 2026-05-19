from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QSlider, QLabel, QSizePolicy,
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QFont


class VideoPlayerWidget(QWidget):
    position_changed = pyqtSignal(int)   # ms
    duration_changed = pyqtSignal(int)   # ms

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._setup_player()

    # ------------------------------------------------------------------ #
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Video-Fläche
        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(280)
        self.video_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.video_widget.setStyleSheet("background-color: #000;")
        layout.addWidget(self.video_widget)

        # Suchleiste
        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderMoved.connect(self._on_seek_moved)
        layout.addWidget(self.seek_slider)

        # Steuerleiste
        controls = QHBoxLayout()
        controls.setSpacing(6)

        self.play_btn = QPushButton("▶")
        self.play_btn.setFixedSize(36, 32)
        self.play_btn.clicked.connect(self.toggle_play)
        controls.addWidget(self.play_btn)

        stop_btn = QPushButton("⏹")
        stop_btn.setFixedSize(36, 32)
        stop_btn.clicked.connect(self.stop)
        controls.addWidget(stop_btn)

        controls.addSpacing(10)
        controls.addWidget(QLabel("🔊"))

        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(80)
        self.vol_slider.setFixedWidth(90)
        self.vol_slider.valueChanged.connect(self._on_volume_changed)
        controls.addWidget(self.vol_slider)

        controls.addStretch()

        self.time_label = QLabel("00:00:00 / 00:00:00")
        self.time_label.setFont(QFont("Consolas", 10))
        controls.addWidget(self.time_label)

        layout.addLayout(controls)

    def _setup_player(self):
        self.player = QMediaPlayer()
        self.audio  = QAudioOutput()
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video_widget)
        self.audio.setVolume(0.8)

        self.player.positionChanged.connect(self._on_position_changed)
        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.playbackStateChanged.connect(self._on_state_changed)

    # ------------------------------------------------------------------ #
    #  Öffentliche API
    # ------------------------------------------------------------------ #
    def load_video(self, path: str):
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def stop(self):
        self.player.stop()

    def seek(self, position_ms: int):
        self.player.setPosition(position_ms)

    def get_position(self) -> int:
        return self.player.position()

    # ------------------------------------------------------------------ #
    #  Interne Slots
    # ------------------------------------------------------------------ #
    def _on_seek_moved(self, value: int):
        self.player.setPosition(value)

    def _on_position_changed(self, pos: int):
        self.seek_slider.setValue(pos)
        self.position_changed.emit(pos)
        self._aktualisiere_zeitanzeige(pos, self.player.duration())

    def _on_duration_changed(self, dur: int):
        self.seek_slider.setRange(0, dur)
        self.duration_changed.emit(dur)
        self._aktualisiere_zeitanzeige(self.player.position(), dur)

    def _on_state_changed(self, state):
        self.play_btn.setText(
            "⏸" if state == QMediaPlayer.PlaybackState.PlayingState else "▶"
        )

    def _on_volume_changed(self, val: int):
        self.audio.setVolume(val / 100.0)

    @staticmethod
    def _ms_zu_zeit(ms: int) -> str:
        s = ms // 1000
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def _aktualisiere_zeitanzeige(self, pos: int, dur: int):
        self.time_label.setText(
            f"{self._ms_zu_zeit(pos)} / {self._ms_zu_zeit(dur)}"
        )
