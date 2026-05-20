import sys
import os

# Ensure src/ is on the path when running from repo root
sys.path.insert(0, os.path.dirname(__file__))


def _resource(relative: str) -> str:
    """Return absolute path to a bundled resource (works for EXE and dev)."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(__file__), "..", relative)


# Make helper available to other modules
import builtins
builtins.resource_path = _resource

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPalette, QColor
from main_window import MainWindow


def _dark_palette() -> QPalette:
    p = QPalette()
    p.setColor(QPalette.ColorRole.Window,          QColor(40, 40, 40))
    p.setColor(QPalette.ColorRole.WindowText,       QColor(220, 220, 220))
    p.setColor(QPalette.ColorRole.Base,             QColor(28, 28, 28))
    p.setColor(QPalette.ColorRole.AlternateBase,    QColor(50, 50, 50))
    p.setColor(QPalette.ColorRole.Text,             QColor(220, 220, 220))
    p.setColor(QPalette.ColorRole.Button,           QColor(55, 55, 55))
    p.setColor(QPalette.ColorRole.ButtonText,       QColor(220, 220, 220))
    p.setColor(QPalette.ColorRole.Highlight,        QColor(42, 130, 218))
    p.setColor(QPalette.ColorRole.HighlightedText,  QColor(0, 0, 0))
    p.setColor(QPalette.ColorRole.Link,             QColor(42, 130, 218))
    p.setColor(QPalette.ColorRole.ToolTipBase,      QColor(30, 30, 30))
    p.setColor(QPalette.ColorRole.ToolTipText,      QColor(220, 220, 220))
    return p


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("VectorCut Studio")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("VectorCut")
    app.setStyle("Fusion")
    app.setPalette(_dark_palette())
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
