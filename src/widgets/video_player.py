"""
Video preview player with transport controls.
"""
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
        self._build_ui()
        self._build_player()

    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self._video = QVideoWidget()
        self._video.setMinimumHeight(280)
        self._video.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._video.setStyleSheet("background-color: #000;")
        layout.addWidget(self._video)

        self._seek = QSlider(Qt.Orientation.Horizontal)
        self._seek.setRange(0, 0)
        self._seek.sliderMoved.connect(self._on_seek)
        layout.addWidget(self._seek)

        bar = QHBoxLayout()
        bar.setSpacing(6)

        self._play_btn = QPushButton("▶")
        self._play_btn.setFixedSize(36, 32)
        self._play_btn.clicked.connect(self.toggle_play)
        bar.addWidget(self._play_btn)

        stop_btn = QPushButton("⏹")
        stop_btn.setFixedSize(36, 32)
        stop_btn.clicked.connect(self.stop)
        bar.addWidget(stop_btn)

        bar.addSpacing(10)
        bar.addWidget(QLabel("🔊"))

        self._vol = QSlider(Qt.Orientation.Horizontal)
        self._vol.setRange(0, 100)
        self._vol.setValue(80)
        self._vol.setFixedWidth(90)
        self._vol.valueChanged.connect(self._on_volume)
        bar.addWidget(self._vol)

        bar.addStretch()

        self._time_lbl = QLabel("00:00 / 00:00")
        self._time_lbl.setFont(QFont("Arial", 9))
        bar.addWidget(self._time_lbl)

        layout.addLayout(bar)

    def _build_player(self):
        self._player = QMediaPlayer(self)
        self._audio  = QAudioOutput(self)
        self._player.setAudioOutput(self._audio)
        self._player.setVideoOutput(self._video)
        self._player.positionChanged.connect(self._on_position)
        self._player.durationChanged.connect(self._on_duration)
        self._player.playbackStateChanged.connect(self._on_state)
        self._audio.setVolume(0.8)

    # ------------------------------------------------------------------
    def load(self, path: str):
        self._player.setSource(QUrl.fromLocalFile(path))
        self._player.stop()
        self._seek.setValue(0)
        self._time_lbl.setText("00:00 / 00:00")
        self._play_btn.setText("▶")

    def toggle_play(self):
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
        else:
            self._player.play()

    def stop(self):
        self._player.stop()
        self._seek.setValue(0)
        self._play_btn.setText("▶")

    def seek(self, ms: int):
        self._player.setPosition(ms)

    def position(self) -> int:
        return self._player.position()

    # ------------------------------------------------------------------
    def _on_seek(self, value: int):
        self._player.setPosition(value)

    def _on_volume(self, value: int):
        self._audio.setVolume(value / 100.0)

    def _on_position(self, pos: int):
        self._seek.blockSignals(True)
        self._seek.setValue(pos)
        self._seek.blockSignals(False)
        self.position_changed.emit(pos)
        self._update_label(pos, self._player.duration())

    def _on_duration(self, dur: int):
        self._seek.setRange(0, dur)
        self.duration_changed.emit(dur)
        self._update_label(self._player.position(), dur)

    def _on_state(self, state):
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self._play_btn.setText("⏸" if playing else "▶")

    def _update_label(self, pos: int, dur: int):
        self._time_lbl.setText(f"{self._fmt(pos)} / {self._fmt(dur)}")

    @staticmethod
    def _fmt(ms: int) -> str:
        s = ms // 1000
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
