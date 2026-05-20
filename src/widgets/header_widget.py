import builtins
import os

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QSizePolicy
from PyQt6.QtGui import QPixmap, QFont, QPainter, QLinearGradient, QColor
from PyQt6.QtCore import Qt


class HeaderWidget(QWidget):
    HEIGHT = 48

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(self.HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._build_ui()

    def _build_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(12)

        path = builtins.resource_path("assets/header.png")
        if os.path.exists(path):
            pix_label = QLabel()
            pix = QPixmap(path).scaledToHeight(
                36, Qt.TransformationMode.SmoothTransformation
            )
            pix_label.setPixmap(pix)
            pix_label.setFixedWidth(pix.width())
            layout.addWidget(pix_label)
        else:
            logo = QLabel("✂ VectorCut Studio")
            logo.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
            logo.setStyleSheet("color: #4da6ff; letter-spacing: 1px;")
            layout.addWidget(logo)

        layout.addStretch()

        version = QLabel("v1.0.0")
        version.setFont(QFont("Segoe UI", 9))
        version.setStyleSheet("color: #555;")
        layout.addWidget(version)

    def paintEvent(self, event):
        painter = QPainter(self)
        grad = QLinearGradient(0, 0, 0, self.HEIGHT)
        grad.setColorAt(0, QColor(22, 22, 28))
        grad.setColorAt(1, QColor(18, 18, 24))
        painter.fillRect(self.rect(), grad)
        painter.setPen(QColor(42, 100, 180, 120))
        painter.drawLine(0, self.HEIGHT - 1, self.width(), self.HEIGHT - 1)
        super().paintEvent(event)
