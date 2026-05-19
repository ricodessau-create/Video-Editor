from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QSlider,
    QLabel,
    QSizePolicy,
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QFont


class VideoPlayerWidget(QWidget):
    position_changed = pyqtSignal(int)
    duration_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.player = None
        self.audio_output = None
        self._setup_ui()
        self._setup_player()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(280)
        self.video_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.video_widget.setStyleSheet("background-color: #000;")
        layout.addWidget(self.video_widget)
        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderMoved.connect(self._on_seek_moved)
        layout.addWidget(self.seek_slider)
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
        self.vol_slider.valueChanged.connect(self._on_volume_changed)
        controls.addWidget(self.vol_slider)
        controls.addStretch()
        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setFont(QFont("Arial", 9))
        controls.addWidget(self.time_label)
        layout.addLayout(controls)

    def _setup_player(self):
        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)
        self.player.positionChanged.connect(self._on_position_changed)
        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.playbackStateChanged.connect(self._on_state_changed)
        self.audio_output.setVolume(0.8)

    def load_video(self, path: str):
        url = QUrl.fromLocalFile(path)
        self.player.setSource(url)
        self.player.stop()
        self.seek_slider.setValue(0)
        self.time_label.setText("00:00 / 00:00")
        self.play_btn.setText("▶")

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def stop(self):
        self.player.stop()
        self.seek_slider.setValue(0)
        self.play_btn.setText("▶")

    def _on_seek_moved(self, value: int):
        self.player.setPosition(value)

    def _on_volume_changed(self, value: int):
        self.audio_output.setVolume(value / 100.0)

    def _on_position_changed(self, pos: int):
        self.seek_slider.blockSignals(True)
        self.seek_slider.setValue(pos)
        self.seek_slider.blockSignals(False)
        self.position_changed.emit(pos)
        self._update_time_label(pos, self.player.duration())

    def _on_duration_changed(self, dur: int):
        self.seek_slider.setRange(0, dur)
        self.duration_changed.emit(dur)
        self._update_time_label(self.player.position(), dur)

    def _on_state_changed(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState.PlayingState:
            self.play_btn.setText("⏸")
        else:
            self.play_btn.setText("▶")

    def _update_time_label(self, pos: int, dur: int):
        def fmt(ms: int) -> str:
            s = ms // 1000
            m, s = divmod(s, 60)
            h, m = divmod(m, 60)
            if h:
                return f"{h:02d}:{m:02d}:{s:02d}"
            return f"{m:02d}:{s:02d}"

        self.time_label.setText(f"{fmt(pos)} / {fmt(dur)}")

    def get_position(self) -> int:
        return self.player.position()

    def seek(self, ms: int):
        self.player.setPosition(ms)
