import math

from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, pyqtSignal, QRect, QPoint
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont,
    QPolygon, QLinearGradient,
)

from core.models import TimelineModel, TrackType, Clip, Track, TransitionType

_ACCENT   = QColor(42, 130, 218)
_BG       = QColor(18, 18, 24)
_TRACK_BG = QColor(22, 22, 30)
_RULER_BG = QColor(14, 14, 20)
_LABEL_BG = QColor(26, 26, 35)

_CLIP_COLORS = [
    QColor(30,  90, 180),
    QColor(28, 140,  80),
    QColor(180, 100,  20),
    QColor(130,  40, 180),
    QColor(180,  40,  80),
]
_TR_COLORS = {
    TransitionType.CROSSFADE: QColor(255, 200,   0, 160),
    TransitionType.DIP_BLACK: QColor( 10,  10,  10, 220),
    TransitionType.DIP_WHITE: QColor(240, 240, 240, 200),
}

RULER_H       = 28
TRACK_H       = 44
TRACK_GAP     = 3
LABEL_W       = 72
MARGIN_RIGHT  = 12


class TimelineWidget(QWidget):
    seek_requested = pyqtSignal(int)
    clip_selected  = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self.setMouseTracking(True)
        self.setStyleSheet(
            f"background: rgb({_BG.red()},{_BG.green()},{_BG.blue()});"
        )
        self._model:   TimelineModel | None = None
        self._pos_ms:  int                  = 0
        self._hover_x: int | None           = None
        self._sel_id:  int | None           = None

    def set_timeline(self, model: TimelineModel):
        self._model = model
        self.update()

    def set_playhead(self, ms: int):
        self._pos_ms = ms
        self.update()

    def _ms_to_x(self, ms: int) -> int:
        if not self._model or self._model.duration_ms == 0:
            return LABEL_W
        ratio = ms / self._model.duration_ms
        return int(LABEL_W + ratio * (self.width() - LABEL_W - MARGIN_RIGHT))

    def _x_to_ms(self, x: float) -> int:
        if not self._model or self._model.duration_ms == 0:
            return 0
        span  = max(1, self.width() - LABEL_W - MARGIN_RIGHT)
        ratio = max(0.0, min(1.0, (x - LABEL_W) / span))
        return int(ratio * self._model.duration_ms)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        p.fillRect(0, 0, w, h, _BG)
        p.fillRect(0, 0, LABEL_W, h, _LABEL_BG)
        p.setPen(QPen(QColor(35, 35, 48), 1))
        p.drawLine(LABEL_W, 0, LABEL_W, h)

        if not self._model:
            p.setPen(QColor(80, 80, 100))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "Import media to begin")
            return

        self._draw_ruler(p, w)
        self._draw_tracks(p, w)
        self._draw_playhead(p, h)
        if self._hover_x is not None:
            self._draw_hover(p, h)

    def _draw_ruler(self, p: QPainter, w: int):
        p.fillRect(0, 0, w, RULER_H, _RULER_BG)
        p.setPen(QPen(QColor(35, 35, 55), 1))
        p.drawLine(0, RULER_H - 1, w, RULER_H - 1)

        dur_s = (self._model.duration_ms or 1) / 1000
        step  = max(1, int(dur_s / 20))
        p.setFont(QFont("Consolas", 8))

        for s in range(0, int(dur_s) + 1, step):
            x = self._ms_to_x(s * 1000)
            p.setPen(QPen(QColor(80, 80, 110), 1))
            p.drawLine(x, RULER_H - 10, x, RULER_H - 1)
            p.setPen(QColor(100, 100, 130))
            lbl = f"{s // 60:02d}:{s % 60:02d}"
            p.drawText(x - 16, 4, 32, RULER_H - 12,
                       Qt.AlignmentFlag.AlignCenter, lbl)

        p.setPen(QPen(QColor(45, 45, 65), 1))
        for s in range(0, int(dur_s) + 1, max(1, step // 2)):
            if s % step != 0:
                x = self._ms_to_x(s * 1000)
                p.drawLine(x, RULER_H - 5, x, RULER_H - 1)

    def _draw_tracks(self, p: QPainter, w: int):
        y = RULER_H + 2
        for track in self._model._all_tracks():
            self._draw_track(p, track, y, w)
            y += TRACK_H + TRACK_GAP

    def _draw_track(self, p: QPainter, track: Track, y: int, w: int):
        p.fillRect(LABEL_W, y, w - LABEL_W, TRACK_H, _TRACK_BG)
        p.setPen(QPen(QColor(28, 28, 40), 1))
        p.drawLine(LABEL_W, y + TRACK_H, w, y + TRACK_H)

        is_video = track.track_type == TrackType.VIDEO
        label    = f"{'V' if is_video else 'A'}{track.index + 1}"
        color    = QColor(42, 130, 218) if is_video else QColor(42, 180, 100)

        p.fillRect(4, y + 6, LABEL_W - 8, TRACK_H - 12,
                   QColor(color.red(), color.green(), color.blue(), 30))
        p.setPen(color)
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        p.drawText(4, y, LABEL_W - 8, TRACK_H,
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignHCenter,
                   label)

        for i, clip in enumerate(track.clips):
            self._draw_clip(p, clip, i, y)

    def _draw_clip(self, p: QPainter, clip: Clip, idx: int, y: int):
        x1   = self._ms_to_x(clip.start_time_ms)
        x2   = self._ms_to_x(clip.end_time_ms())
        cw   = max(4, x2 - x1)
        rect = QRect(x1, y + 2, cw, TRACK_H - 4)

        base  = _CLIP_COLORS[idx % len(_CLIP_COLORS)]
        light = base.lighter(130) if clip.id == self._sel_id else base.lighter(110)

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0, light)
        grad.setColorAt(1, base)
        p.fillRect(rect, grad)

        border_color = QColor(255, 200, 0) if clip.id == self._sel_id \
                       else base.darker(160)
        p.setPen(QPen(border_color, 1))
        p.drawRect(rect)

        if clip.transition != TransitionType.NONE:
            tc     = _TR_COLORS.get(clip.transition, QColor(255, 255, 0, 140))
            stripe = min(16, cw // 4)
            p.fillRect(QRect(x1, y + 2, stripe, TRACK_H - 4), tc)

        if cw > 40:
            p.setPen(QPen(QColor(255, 255, 255, 30), 1))
            mid_y = y + TRACK_H // 2
            step  = max(3, cw // 20)
            for bx in range(x1 + 4, x2 - 4, step):
                amp = int(8 * abs(math.sin(bx * 0.3)))
                p.drawLine(bx, mid_y - amp, bx, mid_y + amp)

        if cw > 24:
            p.setPen(QColor(255, 255, 255, 200))
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.drawText(rect.adjusted(6, 2, -4, -2),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       clip.filename)

    def _draw_playhead(self, p: QPainter, h: int):
        x = self._ms_to_x(self._pos_ms)
        p.setPen(QPen(QColor(255, 60, 60), 1))
        p.drawLine(x, RULER_H, x, h)
        p.setBrush(QBrush(QColor(255, 60, 60)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygon([
            QPoint(x - 7, 0),
            QPoint(x + 7, 0),
            QPoint(x + 7, RULER_H - 4),
            QPoint(x,     RULER_H + 4),
            QPoint(x - 7, RULER_H - 4),
        ]))

    def _draw_hover(self, p: QPainter, h: int):
        p.setPen(QPen(QColor(255, 255, 255, 35), 1, Qt.PenStyle.DashLine))
        p.drawLine(self._hover_x, RULER_H, self._hover_x, h)

    def mousePressEvent(self, event):
        x, y = event.position().x(), event.position().y()
        if event.button() == Qt.MouseButton.LeftButton:
            clip = self._clip_at(x, y)
            if clip:
                self._sel_id = clip.id
                self.clip_selected.emit(clip.id)
                self.update()
            else:
                self.seek_requested.emit(self._x_to_ms(x))
        elif event.button() == Qt.MouseButton.RightButton:
            self.seek_requested.emit(self._x_to_ms(x))

    def mouseMoveEvent(self, event):
        self._hover_x = int(event.position().x())
        self.update()

    def leaveEvent(self, _):
        self._hover_x = None
        self.update()

    def _clip_at(self, x: float, y: float) -> Clip | None:
        if not self._model:
            return None
        row_y = RULER_H + 2
        for track in self._model._all_tracks():
            if QRect(LABEL_W, row_y, self.width(), TRACK_H).contains(int(x), int(y)):
                for clip in track.clips:
                    x1 = self._ms_to_x(clip.start_time_ms)
                    x2 = self._ms_to_x(clip.end_time_ms())
                    if QRect(x1, row_y + 2, x2 - x1, TRACK_H - 4).contains(
                            int(x), int(y)):
                        return clip
            row_y += TRACK_H + TRACK_GAP
        return None
