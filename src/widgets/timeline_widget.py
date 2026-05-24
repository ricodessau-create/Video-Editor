import os
from PyQt6.QtWidgets import QWidget, QScrollArea, QVBoxLayout, QMenu
from PyQt6.QtCore import Qt, pyqtSignal, QRect, QPoint, QRectF
from PyQt6.QtGui import (QPainter, QColor, QPen, QBrush, QFont,
                          QPolygon, QLinearGradient, QAction)
from core.project_manager import Clip

VIDEO_TRACKS = 3
AUDIO_TRACKS = 2
RULER_H      = 30
TRACK_H      = 52
LABEL_W      = 60
TRACK_COLORS = [
    QColor(42, 110, 190),
    QColor(42, 160, 100),
    QColor(180, 100, 42),
    QColor(140, 50, 180),
    QColor(180, 50, 90),
]
SELECTED_BORDER = QColor(255, 220, 0)


class TimelineWidget(QWidget):
    seek_requested = pyqtSignal(int)   # ms
    clip_selected  = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._context_menu)
        self.setStyleSheet("background:#1a1a1a;")

        self.clips:     list[Clip]        = []
        self.markers:   list[tuple]       = []   # (seconds, label)
        self.duration   = 0.0
        self.position   = 0.0
        self.pps        = 80.0    # pixels per second
        self.scroll_x   = 0.0
        self.selected_clip: Clip | None   = None
        self._drag_clip: Clip | None      = None
        self._drag_offset = 0.0
        self._hover_x   = None

    # ──────────── Öffentliche API ──────────── #

    def add_clip(self, clip: Clip):
        self.clips.append(clip)
        self.duration = max(self.duration, clip.timeline_end)
        self.update()

    def get_clips(self) -> list[Clip]:
        return self.clips.copy()

    def get_end_time(self) -> float:
        return max((c.timeline_end for c in self.clips), default=0.0)

    def get_selected_clip(self) -> Clip | None:
        return self.selected_clip

    def set_playhead(self, ms: int):
        self.position = ms / 1000.0
        self.update()

    def set_duration(self, ms: int):
        self.duration = max(self.duration, ms / 1000.0)
        self.update()

    def add_marker(self, pos: float, label: str):
        self.markers.append((pos, label))
        self.update()

    def clear_markers(self):
        self.markers.clear()
        self.update()

    def split_at(self, pos: float):
        for clip in self.clips[:]:
            if clip.timeline_start < pos < clip.timeline_end:
                ratio = (pos - clip.timeline_start) / clip.duration
                src_split = clip.source_start + ratio * (clip.source_end - clip.source_start)
                # Zweiter Clip
                c2 = Clip(
                    file_path=clip.file_path,
                    track_index=clip.track_index,
                    track_type=clip.track_type,
                    timeline_start=pos,
                    timeline_end=clip.timeline_end,
                    source_start=src_split,
                    source_end=clip.source_end,
                    effects=clip.effects.copy(),
                )
                clip.timeline_end = pos
                clip.source_end   = src_split
                idx = self.clips.index(clip)
                self.clips.insert(idx + 1, c2)
        self.update()

    def delete_selected(self):
        if self.selected_clip in self.clips:
            self.clips.remove(self.selected_clip)
            self.selected_clip = None
            self.clip_selected.emit(None)
            self.update()

    def clear_all(self):
        self.clips.clear()
        self.selected_clip = None
        self.duration = 0.0
        self.update()

    def zoom(self, factor: float):
        self.pps = max(10.0, min(800.0, self.pps * factor))
        self.update()

    def fit_to_view(self):
        if self.duration > 0:
            self.pps = (self.width() - LABEL_W - 20) / self.duration
        self.update()

    # ──────────── Koordinaten ──────────── #

    def _s_to_x(self, s: float) -> int:
        return LABEL_W + int((s - self.scroll_x) * self.pps)

    def _x_to_s(self, x: float) -> float:
        return (x - LABEL_W) / self.pps + self.scroll_x

    def _track_y(self, idx: int) -> int:
        return RULER_H + idx * TRACK_H

    def _total_tracks(self) -> int:
        return VIDEO_TRACKS + AUDIO_TRACKS

    # ──────────── Paint ──────────── #

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor(22, 22, 22))

        self._draw_tracks_bg(p, w)
        self._draw_ruler(p, w)
        self._draw_clips(p)
        self._draw_markers(p, h)
        self._draw_hover(p, h)
        self._draw_playhead(p, h)

    def _draw_tracks_bg(self, p: QPainter, w: int):
        labels_v = ["V1", "V2", "V3"]
        labels_a = ["A1", "A2"]
        for i in range(VIDEO_TRACKS + AUDIO_TRACKS):
            y = self._track_y(i)
            is_audio = i >= VIDEO_TRACKS
            bg = QColor(28, 28, 28) if i % 2 == 0 else QColor(25, 25, 25)
            p.fillRect(0, y, w, TRACK_H, bg)
            # Track-Label
            lbl = labels_a[i - VIDEO_TRACKS] if is_audio else labels_v[i]
            lbl_color = QColor(100, 160, 220) if not is_audio else QColor(200, 140, 80)
            p.fillRect(0, y, LABEL_W, TRACK_H, QColor(20, 20, 20))
            p.setPen(lbl_color)
            p.setFont(QFont("Arial", 10, QFont.Weight.Bold))
            p.drawText(0, y, LABEL_W, TRACK_H, Qt.AlignmentFlag.AlignCenter, lbl)
            # Trennlinie
            p.setPen(QPen(QColor(35, 35, 35), 1))
            p.drawLine(0, y + TRACK_H - 1, w, y + TRACK_H - 1)

    def _draw_ruler(self, p: QPainter, w: int):
        p.fillRect(0, 0, w, RULER_H, QColor(32, 32, 32))
        p.fillRect(0, RULER_H - 1, w, 1, QColor(50, 50, 50))

        if self.duration <= 0 and not self.clips:
            p.setPen(QColor(80, 80, 80))
            p.setFont(QFont("Arial", 10))
            p.drawText(LABEL_W, 0, w - LABEL_W, RULER_H,
                       Qt.AlignmentFlag.AlignCenter, "Clips importieren und per Doppelklick hinzufügen")
            return

        visible_dur = max(self.duration, 10.0)
        step = self._nice_step(visible_dur / ((w - LABEL_W) / self.pps))
        s = 0.0
        while s <= visible_dur + step:
            x = self._s_to_x(s)
            if LABEL_W <= x <= w:
                p.setPen(QPen(QColor(80, 80, 80), 1))
                p.drawLine(x, RULER_H - 6, x, RULER_H)
                lbl = self._fmt_time(s)
                p.setPen(QColor(160, 160, 160))
                p.setFont(QFont("Arial", 8))
                p.drawText(x - 24, 4, 48, RULER_H - 8, Qt.AlignmentFlag.AlignCenter, lbl)
            s += step

    @staticmethod
    def _nice_step(approx: float) -> float:
        for s in [0.1, 0.25, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600]:
            if approx <= s:
                return s
        return 600

    @staticmethod
    def _fmt_time(s: float) -> str:
        m, s = divmod(int(s), 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

    def _draw_clips(self, p: QPainter):
        for clip in self.clips:
            x1 = self._s_to_x(clip.timeline_start)
            x2 = self._s_to_x(clip.timeline_end)
            y  = self._track_y(clip.track_index)
            if x2 < LABEL_W or x1 > self.width():
                continue
            x1 = max(x1, LABEL_W)

            color = TRACK_COLORS[clip.track_index % len(TRACK_COLORS)]
            rect  = QRect(x1 + 1, y + 2, max(4, x2 - x1 - 2), TRACK_H - 4)

            # Gradient
            grad = QLinearGradient(x1, y + 2, x1, y + TRACK_H - 2)
            grad.setColorAt(0, color.lighter(140))
            grad.setColorAt(1, color)
            p.fillRect(rect, grad)

            # Ausgewählt?
            if clip is self.selected_clip:
                p.setPen(QPen(SELECTED_BORDER, 2))
            else:
                p.setPen(QPen(color.darker(180), 1))
            p.drawRect(rect)

            # Name
            if rect.width() > 30:
                p.setPen(QColor(255, 255, 255))
                p.setFont(QFont("Arial", 8))
                name = os.path.basename(clip.file_path)
                p.drawText(rect.adjusted(4, 2, -2, -2), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, name)

            # Effekt-Indikatoren
            if clip.effects:
                has_fx = any(v and v not in (0, 1.0, 100, False, "", "Arial") for v in clip.effects.values())
                if has_fx:
                    p.setPen(QColor(255, 200, 0))
                    p.setFont(QFont("Arial", 8))
                    p.drawText(rect.adjusted(0, 0, -3, 0),
                               Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, "✦")

    def _draw_markers(self, p: QPainter, h: int):
        for pos, label in self.markers:
            x = self._s_to_x(pos)
            p.setPen(QPen(QColor(60, 220, 120), 1, Qt.PenStyle.DotLine))
            p.drawLine(x, RULER_H, x, h)
            p.setPen(QColor(60, 220, 120))
            p.setFont(QFont("Arial", 8))
            p.drawText(x + 3, RULER_H + 12, label)
            p.setBrush(QBrush(QColor(60, 220, 120)))
            p.drawPolygon(QPolygon([QPoint(x - 4, RULER_H),
                                    QPoint(x + 4, RULER_H),
                                    QPoint(x, RULER_H + 8)]))

    def _draw_hover(self, p: QPainter, h: int):
        if self._hover_x and self._hover_x > LABEL_W:
            p.setPen(QPen(QColor(255, 255, 255, 40), 1, Qt.PenStyle.DashLine))
            p.drawLine(self._hover_x, RULER_H, self._hover_x, h)

    def _draw_playhead(self, p: QPainter, h: int):
        x = self._s_to_x(self.position)
        if LABEL_W <= x <= self.width():
            p.setPen(QPen(QColor(255, 210, 0), 2))
            p.drawLine(x, 0, x, h)
            p.setBrush(QBrush(QColor(255, 210, 0)))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPolygon(QPolygon([QPoint(x - 7, 0),
                                    QPoint(x + 7, 0),
                                    QPoint(x, 14)]))

    # ──────────── Events ──────────── #

    def mousePressEvent(self, ev):
        x = ev.position().x()
        y = ev.position().y()
        if ev.button() == Qt.MouseButton.LeftButton:
            # Clip treffen?
            hit = self._clip_at(x, y)
            if hit:
                self.selected_clip = hit
                self._drag_clip     = hit
                self._drag_offset   = self._x_to_s(x) - hit.timeline_start
                self.clip_selected.emit(hit)
            else:
                self.selected_clip = None
                self.clip_selected.emit(None)
                ms = int(self._x_to_s(x) * 1000)
                self.seek_requested.emit(max(0, ms))
            self.update()

    def mouseMoveEvent(self, ev):
        x = ev.position().x()
        y = ev.position().y()
        self._hover_x = int(x)
        if self._drag_clip and ev.buttons() & Qt.MouseButton.LeftButton:
            new_start = max(0, self._x_to_s(x) - self._drag_offset)
            dur = self._drag_clip.duration
            self._drag_clip.timeline_start = new_start
            self._drag_clip.timeline_end   = new_start + dur
            # Track wechseln
            track = max(0, min(self._total_tracks() - 1,
                               (int(y) - RULER_H) // TRACK_H))
            self._drag_clip.track_index = track
        self.update()

    def mouseReleaseEvent(self, ev):
        self._drag_clip = None

    def mouseDoubleClickEvent(self, ev):
        hit = self._clip_at(ev.position().x(), ev.position().y())
        if hit:
            # Clip in Player laden
            from PyQt6.QtCore import QCoreApplication
            # Signal nach oben weitergeben – MainWindow behandelt es
            pass

    def leaveEvent(self, _):
        self._hover_x = None
        self.update()

    def wheelEvent(self, ev):
        if ev.modifiers() & Qt.KeyboardModifier.ControlModifier:
            factor = 1.15 if ev.angleDelta().y() > 0 else 0.87
            self.zoom(factor)
        else:
            delta = ev.angleDelta().x() or ev.angleDelta().y()
            self.scroll_x = max(0, self.scroll_x - delta / self.pps * 0.5)
            self.update()

    def keyPressEvent(self, ev):
        if ev.key() == Qt.Key.Key_Delete:
            self.delete_selected()

    def _clip_at(self, x: float, y: float) -> Clip | None:
        for clip in reversed(self.clips):
            x1 = self._s_to_x(clip.timeline_start)
            x2 = self._s_to_x(clip.timeline_end)
            ty = self._track_y(clip.track_index)
            if x1 <= x <= x2 and ty <= y <= ty + TRACK_H:
                return clip
        return None

    def _context_menu(self, pos):
        clip = self._clip_at(pos.x(), pos.y())
        menu = QMenu(self)
        if clip:
            menu.addAction("✂ Hier trennen", lambda: self.split_at(self._x_to_s(pos.x())))
            menu.addAction("🗑 Clip löschen", self.delete_selected)
            menu.addSeparator()
            menu.addAction("⏪ Track nach links", lambda: None)
        menu.addAction("📌 Marker setzen", lambda: self.add_marker(self._x_to_s(pos.x()), "Marker"))
        menu.addAction("↔ Anpassen", self.fit_to_view)
        menu.exec(self.mapToGlobal(pos))
