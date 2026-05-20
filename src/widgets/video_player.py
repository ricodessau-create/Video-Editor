from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QSlider, QLabel, QSizePolicy,
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QFont


_BTN_STYLE = """
    QPushButton {{
        background: {bg};
        color: #fff;
        border: none;
        border-radius: 3px;
        font-size: 14px;
        padding: 0;
    }}
    QPushButton:hover {{ background: {hover}; }}
    QPushButton:pressed {{ background: {pressed}; }}
"""


def _transport_btn(text: str, size: int = 32, primary: bool = False) -> QPushButton:
    bg      = "#2a82da" if primary else "#2a2a35"
    hover   = "#3a92ea" if primary else "#353545"
    pressed = "#1a72ca" if primary else "#252530"
    btn = QPushButton(text)
    btn.setFixedSize(size, size)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(_BTN_STYLE.format(bg=bg, hover=hover, pressed=pressed))
    return btn


class VideoPlayerWidget(QWidget):
    position_changed = pyqtSignal(int)
    duration_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: #111118;")
        self._build_ui()
        self._build_player()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._video = QVideoWidget()
        self._video.setMinimumHeight(240)
        self._video.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._video.setStyleSheet("background: #000;")
        layout.addWidget(self._video)

        tc_bar = QWidget()
        tc_bar.setFixedHeight(24)
        tc_bar.setStyleSheet("background: #0e0e14;")
        tc_layout = QHBoxLayout(tc_bar)
        tc_layout.setContentsMargins(10, 0, 10, 0)
        self._time_lbl = QLabel("00:00:00:00")
        self._time_lbl.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self._time_lbl.setStyleSheet("color: #4da6ff; letter-spacing: 2px;")
        tc_layout.addWidget(self._time_lbl)
        tc_layout.addStretch()
        self._dur_lbl = QLabel("00:00:00:00")
        self._dur_lbl.setFont(QFont("Consolas", 10))
        self._dur_lbl.setStyleSheet("color: #555;")
        tc_layout.addWidget(self._dur_lbl)
        layout.addWidget(tc_bar)

        self._seek = QSlider(Qt.Orientation.Horizontal)
        self._seek.setRange(0, 0)
        self._seek.setFixedHeight(14)
        self._seek.setStyleSheet("""
            QSlider::groove:horizontal {
                background: #1e1e2a;
                height: 4px;
                border-radius: 2px;
            }
            QSlider::sub-page:horizontal {
                background: #2a82da;
                height: 4px;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #fff;
                width: 10px;
                height: 10px;
                margin: -3px 0;
                border-radius: 5px;
            }
        """)
        self._seek.sliderMoved.connect(self._on_seek)
        layout.addWidget(self._seek)

        ctrl = QWidget()
        ctrl.setFixedHeight(52)
        ctrl.setStyleSheet("background: #13131a; border-top: 1px solid #22222c;")
        ctrl_layout = QHBoxLayout(ctrl)
        ctrl_layout.setContentsMargins(12, 8, 12, 8)
        ctrl_layout.setSpacing(6)

        self._btn_prev = _transport_btn("⏮", 32)
        self._btn_stop = _transport_btn("⏹", 32)
        self._btn_play = _transport_btn("▶", 40, primary=True)
        self._btn_next = _transport_btn("⏭", 32)

        self._btn_prev.clicked.connect(lambda: self._player.setPosition(0))
        self._btn_play.clicked.connect(self.toggle_play)
        self._btn_stop.clicked.connect(self.stop)
        self._btn_next.clicked.connect(
            lambda: self._player.setPosition(self._player.duration())
        )

        ctrl_layout.addStretch()
        for btn in [self._btn_prev, self._btn_stop,
                    self._btn_play, self._btn_next]:
            ctrl_layout.addWidget(btn)
        ctrl_layout.addStretch()

        vol_lbl = QLabel("VOL")
        vol_lbl.setStyleSheet("color: #555; font-size: 9px; font-weight: bold;")
        ctrl_layout.addWidget(vol_lbl)

        self._vol = QSlider(Qt.Orientation.Horizontal)
        self._vol.setRange(0, 100)
        self._vol.setValue(80)
        self._vol.setFixedWidth(80)
        self._vol.setStyleSheet("""
            QSlider::groove:horizontal {
                background: #2a2a35; height: 3px; border-radius: 1px;
            }
            QSlider::sub-page:horizontal {
                background: #4da6ff; height: 3px; border-radius: 1px;
            }
            QSlider::handle:horizontal {
                background: #fff; width: 8px; height: 8px;
                margin: -2px 0; border-radius: 4px;
            }
        """)
        self._vol.valueChanged.connect(self._on_volume)
        ctrl_layout.addWidget(self._vol)
        layout.addWidget(ctrl)

    def _build_player(self):
        self._player = QMediaPlayer(self)
        self._audio  = QAudioOutput(self)
        self._player.setAudioOutput(self._audio)
        self._player.setVideoOutput(self._video)
        self._player.positionChanged.connect(self._on_position)
        self._player.durationChanged.connect(self._on_duration)
        self._player.playbackStateChanged.connect(self._on_state)
        self._audio.setVolume(0.8)

    def load(self, path: str):
        self._player.setSource(QUrl.fromLocalFile(path))
        self._player.stop()
        self._seek.setValue(0)
        self._btn_play.setText("▶")

    def toggle_play(self):
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
        else:
            self._player.play()

    def stop(self):
        self._player.stop()
        self._seek.setValue(0)
        self._btn_play.setText("▶")

    def seek(self, ms: int):
        self._player.setPosition(ms)

    def position(self) -> int:
        return self._player.position()

    def _on_seek(self, value: int):
        self._player.setPosition(value)

    def _on_volume(self, value: int):
        self._audio.setVolume(value / 100.0)

    def _on_position(self, pos: int):
        self._seek.blockSignals(True)
        self._seek.setValue(pos)
        self._seek.blockSignals(False)
        self.position_changed.emit(pos)
        self._time_lbl.setText(self._fmt(pos))

    def _on_duration(self, dur: int):
        self._seek.setRange(0, dur)
        self.duration_changed.emit(dur)
        self._dur_lbl.setText(self._fmt(dur))

    def _on_state(self, state):
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self._btn_play.setText("⏸" if playing else "▶")

    @staticmethod
    def _fmt(ms: int) -> str:
        s = ms // 1000
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        frames = (ms % 1000) // 33
        return f"{h:02d}:{m:02d}:{s:02d}:{frames:02d}"
