from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, pyqtSignal, QRect, QPoint
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygon


CLIP_FARBEN = [
    QColor(42, 130, 218),
    QColor(42, 180, 100),
    QColor(218, 130, 42),
    QColor(160, 60, 210),
    QColor(210, 60, 100),
]


class TimelineWidget(QWidget):
    seek_requested = pyqtSignal(int)
    cut_requested  = pyqtSignal(int)

    RULER_H   = 28
    TRACK_Y   = 36
    TRACK_H   = 60
    MARGIN    = 30

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(150)
        self.setMouseTracking(True)
        self.setStyleSheet("background-color: #1e1e1e;")

        self.duration_ms  = 0
        self.position_ms  = 0
        self.cut_points   : list[int] = []
        self.hover_x      : int | None = None

    # ------------------------------------------------------------------ #
    #  Öffentliche API
    # ------------------------------------------------------------------ #
    def load_video(self, path: str, info: dict):
        try:
            self.duration_ms = int(float(info.get("duration_seconds", 0)) * 1000)
        except (ValueError, TypeError):
            self.duration_ms = 0
        self.cut_points = []
        self.update()

    def set_duration(self, ms: int):
        self.duration_ms = ms
        self.update()

    def set_playhead(self, ms: int):
        self.position_ms = ms
        self.update()

    def add_cut_point(self, ms: int):
        if ms not in self.cut_points:
            self.cut_points.append(ms)
            self.cut_points.sort()
        self.update()

    def clear_cuts(self):
        self.cut_points.clear()
        self.update()

    def get_cut_points(self) -> list[int]:
        return self.cut_points.copy()

    # ------------------------------------------------------------------ #
    #  Koordinatenumrechnung
    # ------------------------------------------------------------------ #
    def _ms_to_x(self, ms: int) -> int:
        if self.duration_ms == 0:
            return self.MARGIN
        ratio = ms / self.duration_ms
        return int(self.MARGIN + ratio * (self.width() - 2 * self.MARGIN))

    def _x_to_ms(self, x: float) -> int:
        if self.duration_ms == 0:
            return 0
        ratio = (x - self.MARGIN) / max(1, self.width() - 2 * self.MARGIN)
        return int(max(0.0, min(1.0, ratio)) * self.duration_ms)

    # ------------------------------------------------------------------ #
    #  Zeichnen
    # ------------------------------------------------------------------ #
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Hintergrund
        p.fillRect(0, 0, w, h, QColor(28, 28, 28))

        if self.duration_ms == 0:
            p.setPen(QColor(100, 100, 100))
            p.setFont(QFont("Arial", 11))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "Kein Video geladen\n(Datei öffnen, dann wird die Timeline angezeigt)")
            return

        self._draw_ruler(p, w)
        self._draw_track(p, w, h)
        self._draw_hover(p, h)
        self._draw_cut_points(p, h)
        self._draw_playhead(p, h)

    def _draw_ruler(self, p: QPainter, w: int):
        p.fillRect(0, 0, w, self.RULER_H, QColor(40, 40, 40))
        p.setPen(QPen(QColor(160, 160, 160)))
        p.setFont(QFont("Arial", 8))

        dur_s = self.duration_ms / 1000
        step  = max(1, int(dur_s / 20))
        for s in range(0, int(dur_s) + 1, step):
            x = self._ms_to_x(s * 1000)
            p.drawLine(x, self.RULER_H - 8, x, self.RULER_H)
            lbl = f"{s // 60:02d}:{s % 60:02d}"
            p.drawText(x - 16, 4, 32, self.RULER_H - 8,
                       Qt.AlignmentFlag.AlignCenter, lbl)

    def _draw_track(self, p: QPainter, w: int, h: int):
        # Spur-Hintergrund
        p.fillRect(0, self.TRACK_Y, w, self.TRACK_H, QColor(38, 38, 38))

        # Track-Beschriftung
        p.setPen(QColor(140, 140, 140))
        p.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        p.drawText(4, self.TRACK_Y, self.MARGIN - 4, self.TRACK_H,
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, "V1")

        # Segmente
        punkte = [0] + self.cut_points + [self.duration_ms]
        for i in range(len(punkte) - 1):
            x1 = self._ms_to_x(punkte[i])
            x2 = self._ms_to_x(punkte[i + 1])
            farbe = CLIP_FARBEN[i % len(CLIP_FARBEN)]
            rect  = QRect(x1 + 1, self.TRACK_Y + 2, x2 - x1 - 2, self.TRACK_H - 4)
            p.fillRect(rect, farbe)
            p.setPen(QPen(farbe.darker(160), 1))
            p.drawRect(rect)

    def _draw_hover(self, p: QPainter, h: int):
        if self.hover_x is not None:
            p.setPen(QPen(QColor(255, 255, 255, 60), 1, Qt.PenStyle.DashLine))
            p.drawLine(self.hover_x, self.RULER_H, self.hover_x, h - 10)

    def _draw_cut_points(self, p: QPainter, h: int):
        p.setPen(QPen(QColor(255, 60, 60), 2))
        p.setBrush(QBrush(QColor(255, 60, 60)))
        for ms in self.cut_points:
            x = self._ms_to_x(ms)
            p.drawLine(x, self.RULER_H, x, h - 10)
            triangle = QPolygon([
                QPoint(x - 5, self.RULER_H),
                QPoint(x + 5, self.RULER_H),
                QPoint(x, self.RULER_H + 10),
            ])
            p.drawPolygon(triangle)

    def _draw_playhead(self, p: QPainter, h: int):
        x = self._ms_to_x(self.position_ms)
        p.setPen(QPen(QColor(255, 210, 0), 2))
        p.setBrush(QBrush(QColor(255, 210, 0)))
        p.drawLine(x, 0, x, h)
        kopf = QPolygon([
            QPoint(x - 6, 0),
            QPoint(x + 6, 0),
            QPoint(x, 12),
        ])
        p.drawPolygon(kopf)

    # ------------------------------------------------------------------ #
    #  Maus-Events
    # ------------------------------------------------------------------ #
    def mousePressEvent(self, event):
        ms = self._x_to_ms(event.position().x())
        if event.button() == Qt.MouseButton.LeftButton:
            self.seek_requested.emit(ms)
        elif event.button() == Qt.MouseButton.RightButton:
            self.cut_requested.emit(ms)

    def mouseMoveEvent(self, event):
        self.hover_x = int(event.position().x())
        self.update()

    def leaveEvent(self, _):
        self.hover_x = None
        self.update()
