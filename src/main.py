import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPalette, QColor
from main_window import MainWindow


def dark_palette(app: QApplication) -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window,          QColor(40, 40, 40))
    palette.setColor(QPalette.ColorRole.WindowText,      QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.Base,            QColor(28, 28, 28))
    palette.setColor(QPalette.ColorRole.AlternateBase,   QColor(50, 50, 50))
    palette.setColor(QPalette.ColorRole.Text,            QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.Button,          QColor(55, 55, 55))
    palette.setColor(QPalette.ColorRole.ButtonText,      QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.Highlight,       QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(0, 0, 0))
    palette.setColor(QPalette.ColorRole.Link,            QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.ToolTipBase,     QColor(30, 30, 30))
    palette.setColor(QPalette.ColorRole.ToolTipText,     QColor(220, 220, 220))
    return palette


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Video Editor")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("MeinStudio")
    app.setStyle("Fusion")
    app.setPalette(dark_palette(app))

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
