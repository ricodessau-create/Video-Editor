import os

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QToolBar, QFileDialog, QMessageBox, QLabel,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QKeySequence

from widgets.video_player import VideoPlayerWidget
from widgets.timeline_widget import TimelineWidget
from widgets.export_dialog import ExportDialog
from core.video_processor import VideoProcessor


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Video Editor")
        self.setMinimumSize(1200, 720)
        self.resize(1440, 860)

        self.processor   = VideoProcessor()
        self.current_file = None

        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._connect_signals()
        self.statusBar().showMessage("Bereit — Datei öffnen um zu beginnen.")

    # ------------------------------------------------------------------ #
    #  UI-Aufbau
    # ------------------------------------------------------------------ #
    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # Oberer Bereich: Player + Eigenschaften
        upper = QWidget()
        upper_layout = QHBoxLayout(upper)
        upper_layout.setContentsMargins(6, 6, 6, 6)
        upper_layout.setSpacing(6)

        self.video_player = VideoPlayerWidget()
        upper_layout.addWidget(self.video_player, 3)

        upper_layout.addWidget(self._build_properties_panel(), 1)

        splitter.addWidget(upper)

        # Unterer Bereich: Timeline
        self.timeline = TimelineWidget()
        splitter.addWidget(self.timeline)
        splitter.setSizes([560, 200])

        root.addWidget(splitter)

    def _build_properties_panel(self) -> QWidget:
        panel = QWidget()
        panel.setMinimumWidth(200)
        panel.setMaximumWidth(320)
        panel.setStyleSheet("background-color: #2a2a2a; border-left: 1px solid #444;")
        layout = QVBoxLayout(panel)

        titel = QLabel("Eigenschaften")
        titel.setStyleSheet("font-weight: bold; font-size: 14px; padding: 10px 8px 4px;")
        layout.addWidget(titel)

        self.info_label = QLabel("Kein Video geladen.")
        self.info_label.setWordWrap(True)
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.info_label.setStyleSheet("color: #aaa; padding: 8px; line-height: 1.6;")
        layout.addWidget(self.info_label)
        layout.addStretch()
        return panel

    # ------------------------------------------------------------------ #
    #  Menü
    # ------------------------------------------------------------------ #
    def _setup_menu(self):
        bar = self.menuBar()

        # Datei
        datei = bar.addMenu("Datei")
        self._action(datei, "Öffnen …",     QKeySequence.StandardKey.Open,  self.video_oeffnen)
        datei.addSeparator()
        self._action(datei, "Exportieren …", "Ctrl+E", self.exportieren)
        datei.addSeparator()
        self._action(datei, "Beenden",       QKeySequence.StandardKey.Quit,  self.close)

        # Bearbeiten
        bearbeiten = bar.addMenu("Bearbeiten")
        self._action(bearbeiten, "Schnittmarke setzen", "Ctrl+K", self.video_schneiden)
        self._action(bearbeiten, "Alle Marken löschen", "Ctrl+Shift+K",
                     lambda: (self.timeline.clear_cuts(), self.statusBar().showMessage("Alle Schnittmarken gelöscht.")))

        # Hilfe
        hilfe = bar.addMenu("Hilfe")
        self._action(hilfe, "Über Video Editor", None, self._zeige_ueber)

    def _action(self, menu, name, shortcut, slot):
        act = QAction(name, self)
        if shortcut:
            act.setShortcut(shortcut)
        act.triggered.connect(slot)
        menu.addAction(act)

    # ------------------------------------------------------------------ #
    #  Toolbar
    # ------------------------------------------------------------------ #
    def _setup_toolbar(self):
        tb = self.addToolBar("Werkzeuge")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        tb.setStyleSheet("QToolBar { spacing: 4px; padding: 2px; }")

        for label, slot in [
            ("📂  Öffnen",        self.video_oeffnen),
            ("✂  Schneiden",      self.video_schneiden),
            ("💾  Exportieren",   self.exportieren),
        ]:
            act = QAction(label, self)
            act.triggered.connect(slot)
            tb.addAction(act)
            tb.addSeparator()

    # ------------------------------------------------------------------ #
    #  Signalverbindungen
    # ------------------------------------------------------------------ #
    def _connect_signals(self):
        self.video_player.position_changed.connect(self.timeline.set_playhead)
        self.video_player.duration_changed.connect(self.timeline.set_duration)
        self.timeline.seek_requested.connect(self.video_player.seek)
        self.timeline.cut_requested.connect(self._marke_setzen)

    # ------------------------------------------------------------------ #
    #  Aktionen
    # ------------------------------------------------------------------ #
    def video_oeffnen(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Video öffnen", "",
            "Videodateien (*.mp4 *.avi *.mkv *.mov *.wmv *.flv *.webm);;Alle Dateien (*)"
        )
        if not path:
            return

        self.current_file = path
        self.video_player.load_video(path)

        info = self.processor.get_video_info(path)
        if info:
            self.info_label.setText(
                f"<b>{os.path.basename(path)}</b><br>"
                f"Dauer: {info.get('duration', '?')}<br>"
                f"Auflösung: {info.get('width', '?')}×{info.get('height', '?')}<br>"
                f"Codec: {info.get('codec', '?')}<br>"
                f"FPS: {info.get('fps', '?')}<br>"
                f"Format: {info.get('format', '?')}<br>"
                f"Größe: {info.get('size', '?')}"
            )
            self.timeline.load_video(path, info)

        self.statusBar().showMessage(f"Geladen: {os.path.basename(path)}")

    def video_schneiden(self):
        if not self.current_file:
            QMessageBox.warning(self, "Kein Video", "Bitte zuerst ein Video laden.")
            return
        self._marke_setzen(self.video_player.get_position())

    def _marke_setzen(self, position_ms: int):
        self.timeline.add_cut_point(position_ms)
        s = position_ms / 1000
        self.statusBar().showMessage(f"Schnittmarke bei {s:.2f} s gesetzt.")

    def exportieren(self):
        if not self.current_file:
            QMessageBox.warning(self, "Kein Video", "Bitte zuerst ein Video laden.")
            return

        dialog = ExportDialog(self, self.current_file, self.timeline.get_cut_points())
        if not dialog.exec():
            return

        cfg = dialog.get_settings()
        if not cfg["output_path"]:
            QMessageBox.warning(self, "Fehlender Pfad", "Bitte einen Ausgabepfad angeben.")
            return

        self.statusBar().showMessage("Exportiere …")
        ok = self.processor.export_video(
            self.current_file,
            cfg["output_path"],
            cfg["start_time"],
            cfg["end_time"],
            cfg["format"],
            cfg["quality"],
        )

        if ok:
            QMessageBox.information(self, "Erfolg", f"Export abgeschlossen:\n{cfg['output_path']}")
            self.statusBar().showMessage("Export erfolgreich abgeschlossen.")
        else:
            QMessageBox.critical(self, "Fehler",
                "Export fehlgeschlagen.\nBitte sicherstellen, dass FFmpeg installiert ist.")
            self.statusBar().showMessage("Export fehlgeschlagen.")

    def _zeige_ueber(self):
        QMessageBox.about(self, "Über Video Editor",
            "<b>Video Editor v1.0.0</b><br><br>"
            "Einfacher Video-Editor für Windows.<br>"
            "Entwickelt mit Python 3 und PyQt6.<br><br>"
            "Videoverarbeitung: FFmpeg")
