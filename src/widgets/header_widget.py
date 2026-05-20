"""
Header banner shown at the top of the main window.
Displays assets/header.png scaled to full width.
Falls back to a styled text label if the file is missing.
"""
import builtins
import os

from PyQt6.QtWidgets import QLabel, QSizePolicy
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt


class HeaderWidget(QLabel):
    _HEADER_HEIGHT = 80  # Display height in px — original 1983x793 is scaled down

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(self._HEADER_HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #1a1a2e;")
        self._load()

    def _load(self):
        path = builtins.resource_path("assets/header.png")
        if not os.path.exists(path):
            # Graceful fallback — app still works without the image
            self.setText("VectorCut Studio")
            self.setStyleSheet(
                "background-color: #1a1a2e;"
                "color: #2a82da;"
                "font-size: 22px;"
                "font-weight: bold;"
                "letter-spacing: 3px;"
            )
            return
        pix = QPixmap(path)
        self.setPixmap(
            pix.scaledToHeight(
                self._HEADER_HEIGHT,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
