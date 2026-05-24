import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import QApplication, QSplashScreen
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPalette, QColor, QPixmap, QPainter, QFont, QLinearGradient, QRadialGradient
from main_window import MainWindow


def build_splash() -> QSplashScreen:
    pm = QPixmap(700, 350)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    grad = QLinearGradient(0, 0, 700, 350)
    grad.setColorAt(0.0, QColor(15, 15, 30))
    grad.setColorAt(1.0, QColor(30, 15, 50))
    p.fillRect(0, 0, 700, 350, grad)
    # Glow
    rg = QRadialGradient(350, 150, 200)
    rg.setColorAt(0, QColor(42, 130, 218, 60))
    rg.setColorAt(1, QColor(0, 0, 0, 0))
    p.fillRect(0, 0, 700, 350, rg)
    # Titel
    p.setPen(QColor(255, 255, 255))
    p.setFont(QFont("Arial", 42, QFont.Weight.Bold))
    p.drawText(0, 60, 700, 100, Qt.AlignmentFlag.AlignCenter, "🎬 Video Editor Pro")
    p.setPen(QColor(42, 130, 218))
    p.setFont(QFont("Arial", 16))
    p.drawText(0, 170, 700, 40, Qt.AlignmentFlag.AlignCenter, "Professional Edition  •  FFmpeg Powered")
    p.setPen(QColor(120, 120, 120))
    p.setFont(QFont("Arial", 11))
    p.drawText(0, 305, 700, 30, Qt.AlignmentFlag.AlignCenter, "Wird geladen …")
    p.end()
    return QSplashScreen(pm, Qt.WindowType.WindowStaysOnTopHint)


def dark_palette() -> QPalette:
    pal = QPalette()
    col = {
        QPalette.ColorRole.Window:          QColor(38, 38, 38),
        QPalette.ColorRole.WindowText:      QColor(218, 218, 218),
        QPalette.ColorRole.Base:            QColor(24, 24, 24),
        QPalette.ColorRole.AlternateBase:   QColor(46, 46, 46),
        QPalette.ColorRole.Text:            QColor(218, 218, 218),
        QPalette.ColorRole.Button:          QColor(50, 50, 50),
        QPalette.ColorRole.ButtonText:      QColor(218, 218, 218),
        QPalette.ColorRole.Highlight:       QColor(42, 130, 218),
        QPalette.ColorRole.HighlightedText: QColor(0, 0, 0),
        QPalette.ColorRole.Link:            QColor(42, 130, 218),
        QPalette.ColorRole.ToolTipBase:     QColor(28, 28, 28),
        QPalette.ColorRole.ToolTipText:     QColor(218, 218, 218),
        QPalette.ColorRole.Dark:            QColor(18, 18, 18),
        QPalette.ColorRole.Mid:             QColor(42, 42, 42),
        QPalette.ColorRole.Shadow:          QColor(0, 0, 0),
    }
    for role, color in col.items():
        pal.setColor(role, color)
    return pal


STYLESHEET = """
QToolTip{color:#ddd;background:#1e1e1e;border:1px solid #555;padding:4px;border-radius:3px}
QGroupBox{border:1px solid #484848;border-radius:5px;margin-top:10px;padding-top:10px;font-weight:bold}
QGroupBox::title{subcontrol-origin:margin;left:10px;color:#2a82da}
QSlider::groove:horizontal{height:4px;background:#3a3a3a;border-radius:2px}
QSlider::handle:horizontal{width:14px;height:14px;margin:-5px 0;background:#2a82da;border-radius:7px}
QSlider::handle:horizontal:hover{background:#4a9cf0}
QSlider::sub-page:horizontal{background:#2a82da;border-radius:2px}
QTabBar::tab{padding:7px 16px;background:#303030;border:none}
QTabBar::tab:selected{background:#2a82da;color:#fff}
QTabBar::tab:hover:!selected{background:#404040}
QPushButton{padding:5px 14px;border-radius:4px;border:1px solid #555;background:#3a3a3a}
QPushButton:hover{background:#454545;border-color:#2a82da}
QPushButton:pressed{background:#2a82da;color:#fff}
QPushButton:disabled{color:#666;border-color:#444}
QComboBox{padding:4px 8px;border:1px solid #555;border-radius:4px;background:#3a3a3a}
QComboBox:hover{border-color:#2a82da}
QComboBox::drop-down{border:none;width:20px}
QSpinBox,QDoubleSpinBox{padding:3px 8px;border:1px solid #555;border-radius:4px;background:#3a3a3a}
QSpinBox:focus,QDoubleSpinBox:focus,QLineEdit:focus{border-color:#2a82da}
QLineEdit{padding:4px 8px;border:1px solid #555;border-radius:4px;background:#3a3a3a}
QProgressBar{border:1px solid #555;border-radius:4px;text-align:center;background:#2a2a2a}
QProgressBar::chunk{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1a6ab5,stop:1 #2a82da);border-radius:3px}
QScrollArea{border:none}
QDockWidget::title{background:#2a2a2a;padding:6px;border-bottom:1px solid #444;font-weight:bold}
QMenuBar::item:selected{background:#2a82da}
QMenu::item:selected{background:#2a82da}
QHeaderView::section{background:#2a2a2a;border:1px solid #3a3a3a;padding:4px}
QCheckBox::indicator{width:16px;height:16px;border:1px solid #555;border-radius:3px;background:#3a3a3a}
QCheckBox::indicator:checked{background:#2a82da;border-color:#2a82da}
"""


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("Video Editor Pro")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("ProStudio")
    app.setStyle("Fusion")
    app.setPalette(dark_palette())
    app.setStyleSheet(STYLESHEET)

    splash = build_splash()
    splash.show()
    app.processEvents()

    win = MainWindow()
    QTimer.singleShot(1800, lambda: (splash.finish(win), win.show()))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
