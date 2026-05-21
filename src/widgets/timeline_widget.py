import math

from PyQt6.QtWidgets import QWidget, QMenu
from PyQt6.QtCore import Qt, pyqtSignal, QRect, QPoint, QRectF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont,
    QPolygon, QLinearGradient, QCursor,
)

from core.models import TimelineModel, TrackType, Clip, Track, TransitionType

_BG       = QColor(15, 15, 20)
_TRACK_BG = QColor(20, 20, 27)
_RULER_BG = QColor(11, 11, 16)
_LABEL_BG = QColor(18, 18, 25)
_GRID     = QColor(28, 28, 38)

_CLIP_COLORS = [
    QColor(25,  80, 165),
    QColor(22, 125,  70),
    QColor(160,  85,  15),
    QColor(110,  30, 160),
    QColor(160,  30,  70),
]
_TR_COLORS = {
    TransitionType.CROSSFADE: QColor(255, 200,   0, 150),
    TransitionType.DIP_BLACK: QColor(  8,   8,   8, 230),
    TransitionType.DIP_WHITE: QColor(235, 235, 235, 210),
}

RULER_H      = 28
TRACK_H      = 48
TRACK_GAP    = 2
LABEL_W      = 80
MARGIN_RIGHT = 12
TRIM_ZONE    = 10


class _DragMode:
    NONE  = 0
    MOVE  = 1
    TRIM_L = 2
    TRIM_R = 3


class TimelineWidget(QWidget):
    seek_requested = pyqtSignal(int)
    clip_selected  = pyqtSignal(int)
    clip_moved     = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self.setMouseTracking(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._context_menu)
        self.setStyleSheet(
            f"background: rgb({_BG.red()},{_BG.green()},{_BG.blue()});"
        )
        self._model:      TimelineModel | None = None
        self._pos_ms:     int                  = 0
        self._hover_x:    int | None           = None
        self._sel_id:     int | None           = None
        self._drag_mode:  int                  = _DragMode.NONE
        self._drag_clip:  Clip | None          = None
        self._drag_start_x: int                = 0
        self._drag_start_ms: int               = 0
        self._drag_start_dur: int              = 0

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
        p.setPen(QPen(QColor(32, 32, 45), 1))
        p.drawLine(LABEL_W, 0, LABEL_W, h)

        if not self._model:
            p.setPen(QColor(70, 70, 90))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "Import media to begin")
            return

        self._draw_ruler(p, w)
        self._draw_grid(p, w, h)
        self._draw_tracks(p, w)
        self._draw_playhead(p, h)
        if self._hover_x is not None and self._drag_mode == _DragMode.NONE:
            self._draw_hover(p, h)

    def _draw_ruler(self, p: QPainter, w: int):
        p.fillRect(0, 0, w, RULER_H, _RULER_BG)
        p.setPen(QPen(QColor(32, 32, 48), 1))
        p.drawLine(0, RULER_H - 1, w, RULER_H - 1)

        dur_s = (self._model.duration_ms or 1) / 1000
        step  = max(1, int(dur_s / 18))
        p.setFont(QFont("Consolas", 8))

        for s in range(0, int(dur_s) + 1, step):
            x = self._ms_to_x(s * 1000)
            p.setPen(QPen(QColor(65, 65, 90), 1))
            p.drawLine(x, RULER_H - 12, x, RULER_H)
            p.setPen(QColor(90, 90, 115))
            lbl = f"{s // 60:02d}:{s % 60:02d}"
            p.drawText(x - 18, 3, 36, RULER_H - 14,
                       Qt.AlignmentFlag.AlignCenter, lbl)

        p.setPen(QPen(QColor(35, 35, 52), 1))
        for s in range(0, int(dur_s) + 1, max(1, step // 2)):
            if s % step != 0:
                x = self._ms_to_x(s * 1000)
                p.drawLine(x, RULER_H - 6, x, RULER_H)

    def _draw_grid(self, p: QPainter, w: int, h: int):
        if not self._model or self._model.duration_ms == 0:
            return
        dur_s = self._model.duration_ms / 1000
        step  = max(1, int(dur_s / 18))
        p.setPen(QPen(_GRID, 1, Qt.PenStyle.DotLine))
        for s in range(0, int(dur_s) + 1, step):
            x = self._ms_to_x(s * 1000)
            p.drawLine(x, RULER_H, x, h)

    def _draw_tracks(self, p: QPainter, w: int):
        y = RULER_H + 2
        for track in self._model._all_tracks():
            self._draw_track(p, track, y, w)
            y += TRACK_H + TRACK_GAP

    def _draw_track(self, p: QPainter, track: Track, y: int, w: int):
        p.fillRect(LABEL_W, y, w - LABEL_W, TRACK_H, _TRACK_BG)
        p.setPen(QPen(QColor(24, 24, 34), 1))
        p.drawLine(LABEL_W, y + TRACK_H, w, y + TRACK_H)

        is_video = track.track_type == TrackType.VIDEO
        label    = f"{'V' if is_video else 'A'}{track.index + 1}"
        color    = QColor(38, 120, 200) if is_video else QColor(38, 165, 90)

        p.fillRect(6, y + 8, LABEL_W - 12, TRACK_H - 16,
                   QColor(color.red(), color.green(), color.blue(), 25))
        p.setPen(color)
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        p.drawText(0, y, LABEL_W, TRACK_H,
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignHCenter,
                   label)

        for i, clip in enumerate(track.clips):
            self._draw_clip(p, clip, i, y)

    def _draw_clip(self, p: QPainter, clip: Clip, idx: int, y: int):
        x1   = self._ms_to_x(clip.start_time_ms)
        x2   = self._ms_to_x(clip.end_time_ms())
        cw   = max(4, x2 - x1)
        rect = QRect(x1, y + 2, cw, TRACK_H - 4)

        selected = clip.id == self._sel_id
        base     = _CLIP_COLORS[idx % len(_CLIP_COLORS)]
        top_col  = base.lighter(145 if selected else 125)

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0.0, top_col)
        grad.setColorAt(0.5, base.lighter(110))
        grad.setColorAt(1.0, base.darker(115))
        p.fillRect(rect, grad)

        border = QColor(255, 190, 0) if selected else base.darker(170)
        border_w = 2 if selected else 1
        p.setPen(QPen(border, border_w))
        p.drawRect(rect)

        if clip.transition != TransitionType.NONE:
            tc     = _TR_COLORS.get(clip.transition, QColor(255, 255, 0, 130))
            stripe = min(14, cw // 5)
            p.fillRect(QRect(x1, y + 2, stripe, TRACK_H - 4), tc)

        if cw > 50:
            p.setPen(QPen(QColor(255, 255, 255, 22), 1))
            mid_y = y + TRACK_H // 2
            step  = max(2, cw // 24)
            for bx in range(x1 + 4, x2 - 4, step):
                amp = int(9 * abs(math.sin(bx * 0.28)))
                p.drawLine(bx, mid_y - amp, bx, mid_y + amp)

        if cw > 28:
            p.setPen(QColor(255, 255, 255, 210))
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.drawText(rect.adjusted(7, 2, -4, -2),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       clip.filename)

        if selected and cw > 12:
            p.setBrush(QBrush(QColor(255, 255, 255, 80)))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRect(x1, y + 2, TRIM_ZONE, TRACK_H - 4))
            p.drawRect(QRect(x2 - TRIM_ZONE, y + 2, TRIM_ZONE, TRACK_H - 4))

    def _draw_playhead(self, p: QPainter, h: int):
        x = self._ms_to_x(self._pos_ms)
        p.setPen(QPen(QColor(220, 50, 50), 1))
        p.drawLine(x, RULER_H, x, h)
        p.setBrush(QBrush(QColor(220, 50, 50)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygon([
            QPoint(x - 7, 0),
            QPoint(x + 7, 0),
            QPoint(x + 7, RULER_H - 4),
            QPoint(x,     RULER_H + 6),
            QPoint(x - 7, RULER_H - 4),
        ]))

    def _draw_hover(self, p: QPainter, h: int):
        p.setPen(QPen(QColor(255, 255, 255, 28), 1, Qt.PenStyle.DashLine))
        p.drawLine(self._hover_x, RULER_H, self._hover_x, h)

    def mousePressEvent(self, event):
        x, y = event.position().x(), event.position().y()
        if event.button() == Qt.MouseButton.LeftButton:
            clip, mode = self._clip_and_mode_at(x, y)
            if clip:
                self._sel_id      = clip.id
                self._drag_clip   = clip
                self._drag_mode   = mode
                self._drag_start_x   = int(x)
                self._drag_start_ms  = clip.start_time_ms
                self._drag_start_dur = clip.duration_ms
                self.clip_selected.emit(clip.id)
                self.update()
            else:
                self._sel_id    = None
                self._drag_mode = _DragMode.NONE
                self.seek_requested.emit(self._x_to_ms(x))
                self.update()
        elif event.button() == Qt.MouseButton.RightButton:
            self.seek_requested.emit(self._x_to_ms(x))

    def mouseMoveEvent(self, event):
        x = event.position().x()
        self._hover_x = int(x)

        if self._drag_mode != _DragMode.NONE and self._drag_clip:
            dx_ms = self._x_to_ms(x) - self._x_to_ms(self._drag_start_x)
            clip  = self._drag_clip

            if self._drag_mode == _DragMode.MOVE:
                new_start = max(0, self._drag_start_ms + dx_ms)
                clip.start_time_ms = new_start
                self._model._recalc_duration()

            elif self._drag_mode == _DragMode.TRIM_L:
                new_start = max(0, self._drag_start_ms + dx_ms)
                new_dur   = self._drag_start_dur - (new_start - self._drag_start_ms)
                if new_dur > 200:
                    clip.start_time_ms = new_start
                    clip.duration_ms   = new_dur
                    self._model._recalc_duration()

            elif self._drag_mode == _DragMode.TRIM_R:
                new_dur = max(200, self._drag_start_dur + dx_ms)
                clip.duration_ms = new_dur
                self._model._recalc_duration()

            self.clip_moved.emit()
            self.update()
            return

        clip, mode = self._clip_and_mode_at(x, event.position().y())
        if mode in (_DragMode.TRIM_L, _DragMode.TRIM_R):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif mode == _DragMode.MOVE:
            self.setCursor(Qt.CursorShape.SizeAllCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

        self.update()

    def mouseReleaseEvent(self, event):
        if self._drag_mode != _DragMode.NONE:
            self._drag_mode  = _DragMode.NONE
            self._drag_clip  = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_S and self._sel_id and self._model:
            self._split_clip(self._sel_id, self._pos_ms)

    def leaveEvent(self, _):
        self._hover_x = None
        self.update()

    def _context_menu(self, pos):
        if not self._sel_id:
            return
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background:#1a1a24; color:#ccc; border:1px solid #2a2a38; }
            QMenu::item:selected { background:#1e3a5f; }
        """)
        split_act  = menu.addAction("Split at Playhead  [S]")
        menu.addSeparator()
        delete_act = menu.addAction("Delete Clip")
        chosen = menu.exec(self.mapToGlobal(pos))
        if chosen == split_act and self._model:
            self._split_clip(self._sel_id, self._pos_ms)
        elif chosen == delete_act and self._model:
            self._model.remove_clip(self._sel_id)
            self._sel_id = None
            self.update()

    def _split_clip(self, clip_id: int, at_ms: int):
        clip = self._model.find_clip(clip_id)
        if not clip or at_ms <= clip.start_time_ms or at_ms >= clip.end_time_ms():
            return
        right_dur          = clip.end_time_ms() - at_ms
        left_dur           = at_ms - clip.start_time_ms
        clip.duration_ms   = left_dur
        self._model.add_clip(
            source_path=clip.source_path,
            track_type=clip.track_type,
            track_index=clip.track_index,
            start_time_ms=at_ms,
            duration_ms=right_dur,
        )
        self._model._recalc_duration()
        self.update()

    def _clip_and_mode_at(self, x: float, y: float):
        if not self._model:
            return None, _DragMode.NONE
        row_y = RULER_H + 2
        for track in self._model._all_tracks():
            if QRect(LABEL_W, row_y, self.width(), TRACK_H).contains(int(x), int(y)):
                for clip in track.clips:
                    x1 = self._ms_to_x(clip.start_time_ms)
                    x2 = self._ms_to_x(clip.end_time_ms())
                    rect = QRect(x1, row_y + 2, x2 - x1, TRACK_H - 4)
                    if rect.contains(int(x), int(y)):
                        if x - x1 < TRIM_ZONE:
                            return clip, _DragMode.TRIM_L
                        if x2 - x < TRIM_ZONE:
                            return clip, _DragMode.TRIM_R
                        return clip, _DragMode.MOVE
            row_y += TRACK_H + TRACK_GAP
        return None, _DragMode.NONE
