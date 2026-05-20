"""
Timeline canvas: ruler + tracks + clips + playhead.
Emits seek_requested(ms) and clip_selected(clip_id).
"""
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, pyqtSignal, QRect, QPoint
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygon

from core.models import TimelineModel, TrackType, Clip, Track, TransitionType

_CLIP_COLORS = [
    QColor(42, 130, 218),
    QColor(42, 180, 100),
    QColor(218, 130, 42),
    QColor(160, 60, 210),
    QColor(210, 60, 100),
]
_TRANSITION_COLORS = {
    TransitionType.CROSSFADE: QColor(255, 200,   0, 180),
    TransitionType.DIP_BLACK: QColor( 20,  20,  20, 220),
    TransitionType.DIP_WHITE: QColor(240, 240, 240, 200),
}


class TimelineWidget(QWidget):
    seek_requested = pyqtSignal(int)
    clip_selected  = pyqtSignal(int)

    RULER_H     = 26
    TRACK_H     = 40
    TRACK_GAP   = 6
    MARGIN_LEFT = 40
    MARGIN_RIGHT = 10

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(220)
        self.setMouseTracking(True)
        self.setStyleSheet("background-color: #1e1e1e;")
        self._model:    TimelineModel | None = None
        self._pos_ms:   int                  = 0
        self._hover_x:  int | None           = None
        self._sel_id:   int | None           = None

    # ------------------------------------------------------------------
    def set_timeline(self, model: TimelineModel):
        self._model = model
        self.update()

    def set_playhead(self, ms: int):
        self._pos_ms = ms
        self.update()

    # ------------------------------------------------------------------
    def _ms_to_x(self, ms: int) -> int:
        if not self._model or self._model.duration_ms == 0:
            return self.MARGIN_LEFT
        ratio = ms / self._model.duration_ms
        return int(self.MARGIN_LEFT
                   + ratio * (self.width() - self.MARGIN_LEFT - self.MARGIN_RIGHT))

    def _x_to_ms(self, x: float) -> int:
        if not self._model or self._model.duration_ms == 0:
            return 0
        span = max(1, self.width() - self.MARGIN_LEFT - self.MARGIN_RIGHT)
        ratio = max(0.0, min(1.0, (x - self.MARGIN_LEFT) / span))
        return int(ratio * self._model.duration_ms)

    # ------------------------------------------------------------------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor(28, 28, 28))

        if not self._model:
            p.setPen(QColor(120, 120, 120))
            p.setFont(QFont("Arial", 11))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "Keine Timeline geladen\nVideo importieren, um zu starten")
            return

        self._draw_ruler(p, w)
        self._draw_tracks(p, w)
        self._draw_playhead(p, h)
        self._draw_hover(p, h)

    def _draw_ruler(self, p: QPainter, w: int):
        p.fillRect(0, 0, w, self.RULER_H, QColor(40, 40, 40))
        p.setPen(QPen(QColor(160, 160, 160)))
        p.setFont(QFont("Arial", 8))
        dur_s  = (self._model.duration_ms or 1) / 1000
        step   = max(1, int(dur_s / 20))
        for s in range(0, int(dur_s) + 1, step):
            x = self._ms_to_x(s * 1000)
            p.drawLine(x, self.RULER_H - 8, x, self.RULER_H)
            lbl = f"{s // 60:02d}:{s % 60:02d}"
            p.drawText(x - 16, 2, 32, self.RULER_H - 10,
                       Qt.AlignmentFlag.AlignCenter, lbl)

    def _draw_tracks(self, p: QPainter, w: int):
        y = self.RULER_H + 4
        for track in self._model._all_tracks():
            self._draw_track(p, track, y, w)
            y += self.TRACK_H + self.TRACK_GAP

    def _draw_track(self, p: QPainter, track: Track, y: int, w: int):
        p.fillRect(0, y, w, self.TRACK_H, QColor(32, 32, 32))
        p.setPen(QColor(140, 140, 140))
        p.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        label = f"{'V' if track.track_type == TrackType.VIDEO else 'A'}{track.index + 1}"
        p.drawText(0, y, self.MARGIN_LEFT - 4, self.TRACK_H,
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                   label)
        for i, clip in enumerate(track.clips):
            self._draw_clip(p, clip, i, y)

    def _draw_clip(self, p: QPainter, clip: Clip, idx: int, y: int):
        x1   = self._ms_to_x(clip.start_time_ms)
        x2   = self._ms_to_x(clip.end_time_ms())
        rect = QRect(x1, y + 2, x2 - x1, self.TRACK_H - 4)

        color = _CLIP_COLORS[idx % len(_CLIP_COLORS)]
        if clip.id == self._sel_id:
            color = color.lighter(130)
        p.fillRect(rect, color)
        p.setPen(QPen(color.darker(160), 1))
        p.drawRect(rect)

        # Transition stripe
        if clip.transition != TransitionType.NONE:
            tc = _TRANSITION_COLORS.get(clip.transition, QColor(255, 255, 0, 150))
            stripe_w = min(18, max(4, rect.width() // 6))
            p.fillRect(QRect(x1, y + 2, stripe_w, self.TRACK_H - 4), tc)

        # Label
        p.setPen(QColor(10, 10, 10))
        p.setFont(QFont("Arial", 8))
        p.drawText(rect.adjusted(4, 2, -4, -2),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   clip.filename)

    def _draw_playhead(self, p: QPainter, h: int):
        x = self._ms_to_x(self._pos_ms)
        p.setPen(QPen(QColor(255, 210, 0), 2))
        p.setBrush(QBrush(QColor(255, 210, 0)))
        p.drawLine(x, 0, x, h)
        p.drawPolygon(QPolygon([QPoint(x-6, 0), QPoint(x+6, 0), QPoint(x, 12)]))

    def _draw_hover(self, p: QPainter, h: int):
        if self._hover_x is None:
            return
        p.setPen(QPen(QColor(255, 255, 255, 60), 1, Qt.PenStyle.DashLine))
        p.drawLine(self._hover_x, self.RULER_H, self._hover_x, h - 4)

    # ------------------------------------------------------------------
    def mousePressEvent(self, event):
        x, y = event.position().x(), event.position().y()
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
            clip = self._clip_at(x, y)
            if clip and event.button() == Qt.MouseButton.LeftButton:
                self._sel_id = clip.id
                self.clip_selected.emit(clip.id)
                self.update()
            else:
                self.seek_requested.emit(self._x_to_ms(x))

    def mouseMoveEvent(self, event):
        self._hover_x = int(event.position().x())
        self.update()

    def leaveEvent(self, _):
        self._hover_x = None
        self.update()

    def _clip_at(self, x: float, y: float) -> Clip | None:
        row_y = self.RULER_H + 4
        for track in self._model._all_tracks():
            if QRect(0, row_y, self.width(), self.TRACK_H).contains(int(x), int(y)):
                for clip in track.clips:
                    x1 = self._ms_to_x(clip.start_time_ms)
                    x2 = self._ms_to_x(clip.end_time_ms())
                    if QRect(x1, row_y+2, x2-x1, self.TRACK_H-4).contains(int(x), int(y)):
                        return clip
            row_y += self.TRACK_H + self.TRACK_GAP
        return None
