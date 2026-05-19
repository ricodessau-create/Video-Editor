import os

from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QToolBar,
    QFileDialog,
    QMessageBox,
    QLabel,
)
from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QAction, QKeySequence, QIcon

from widgets.video_player import VideoPlayerWidget
from widgets.timeline_widget import TimelineWidget
from widgets.export_dialog import ExportDialog
from widgets.media_pool_widget import MediaPoolWidget
from widgets.inspector_widget import InspectorWidget
from core.video_processor import VideoProcessor
from core.timeline_model import TimelineModel, TrackType


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VectorCut Studio")
        self.setMinimumSize(1280, 720)
        self.resize(1440, 860)
        self.setWindowIcon(QIcon("assets/icon_256.png"))
        self.processor = VideoProcessor()
        self.timeline_model = TimelineModel()
        self.current_file = None
        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._connect_signals()
        self.statusBar().showMessage("Bereit — Medien importieren, um zu beginnen.")

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        splitter = QSplitter(Qt.Orientation.Vertical)
        top_split = QSplitter(Qt.Orientation.Horizontal)
        self.media_pool = MediaPoolWidget()
        self.media_pool.setMinimumWidth(220)
        top_split.addWidget(self.media_pool)
        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(6, 6, 6, 6)
        center_layout.setSpacing(6)
        self.video_player = VideoPlayerWidget()
        center_layout.addWidget(self.video_player)
        self.info_label = QLabel("Kein Video geladen.")
        self.info_label.setWordWrap(True)
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.info_label.setStyleSheet("color: #aaa; padding: 4px;")
        center_layout.addWidget(self.info_label)
        top_split.addWidget(center_widget)
        self.inspector = InspectorWidget()
        self.inspector.setMinimumWidth(240)
        self.inspector.setMaximumWidth(320)
        top_split.addWidget(self.inspector)
        top_split.setSizes([260, 800, 260])
        splitter.addWidget(top_split)
        self.timeline = TimelineWidget()
        self.timeline.set_timeline(self.timeline_model)
        splitter.addWidget(self.timeline)
        splitter.setSizes([560, 220])
        root.addWidget(splitter)

    def _setup_menu(self):
        bar = self.menuBar()
        datei = bar.addMenu("Datei")
        self._action(datei, "Öffnen …", QKeySequence.StandardKey.Open, self.video_oeffnen)
        datei.addSeparator()
        self._action(datei, "Exportieren …", "Ctrl+E", self.exportieren)
        datei.addSeparator()
        self._action(datei, "Beenden", QKeySequence.StandardKey.Quit, self.close)
        bearbeiten = bar.addMenu("Bearbeiten")
        self._action(
            bearbeiten,
            "Timeline zurücksetzen",
            "Ctrl+Shift+N",
            self._reset_timeline,
        )
        hilfe = bar.addMenu("Hilfe")
        self._action(hilfe, "Über VectorCut Studio", None, self._zeige_ueber)

    def _action(self, menu, name, shortcut, slot):
        act = QAction(name, self)
        if shortcut:
            act.setShortcut(shortcut)
        act.triggered.connect(slot)
        menu.addAction(act)

    def _setup_toolbar(self):
        tb = self.addToolBar("Werkzeuge")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        tb.setStyleSheet("QToolBar { spacing: 4px; padding: 2px; }")
        for label, slot in [
            ("📂  Öffnen", self.video_oeffnen),
            ("💾  Exportieren", self.exportieren),
        ]:
            act = QAction(label, self)
            act.triggered.connect(slot)
            tb.addAction(act)
            tb.addSeparator()

    def _connect_signals(self):
        self.video_player.position_changed.connect(self.timeline.set_playhead)
        self.video_player.duration_changed.connect(self._on_duration_changed)
        self.timeline.seek_requested.connect(self.video_player.seek)
        self.timeline.clip_selected.connect(self._on_clip_selected)
        self.media_pool.file_added.connect(self._on_media_added)
        self.media_pool.file_selected.connect(self._on_media_selected)

    def _on_duration_changed(self, ms: int):
        if self.timeline_model.duration_ms == 0:
            self.timeline_model.duration_ms = ms
            self.timeline.update()

    def _on_clip_selected(self, clip_id: int):
        clip = self.timeline_model.find_clip_by_id(clip_id)
        self.inspector.set_clip(clip)

    def _on_media_added(self, path: str):
        info = self.processor.get_video_info(path)
        if info and info.get("duration_seconds"):
            dur_ms = int(float(info["duration_seconds"]) * 1000)
        else:
            dur_ms = 0
        self.timeline_model.add_clip(
            source_path=path,
            track_type=TrackType.VIDEO,
            track_index=0,
            start_time_ms=0,
            duration_ms=dur_ms,
        )
        self.timeline.set_timeline(self.timeline_model)
        self.timeline.update()

    def _on_media_selected(self, path: str):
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
        else:
            self.info_label.setText(os.path.basename(path))
        self.statusBar().showMessage(f"Geladen: {os.path.basename(path)}")

    def video_oeffnen(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Video öffnen",
            "",
            "Videodateien (*.mp4 *.avi *.mkv *.mov *.wmv *.flv *.webm);;Alle Dateien (*)",
        )
        if not path:
            return
        self.media_pool.add_item(path)
        self._on_media_selected(path)
        info = self.processor.get_video_info(path)
        if info and info.get("duration_seconds"):
            dur_ms = int(float(info["duration_seconds"]) * 1000)
        else:
            dur_ms = 0
        self.timeline_model = TimelineModel()
        self.timeline_model.add_clip(
            source_path=path,
            track_type=TrackType.VIDEO,
            track_index=0,
            start_time_ms=0,
            duration_ms=dur_ms,
        )
        self.timeline.set_timeline(self.timeline_model)
        self.timeline.update()

    def _reset_timeline(self):
        self.timeline_model = TimelineModel()
        self.timeline.set_timeline(self.timeline_model)
        self.inspector.set_clip(None)
        self.timeline.update()
        self.statusBar().showMessage("Timeline zurückgesetzt.")

    def exportieren(self):
        if not self.current_file:
            QMessageBox.warning(self, "Kein Video", "Bitte zuerst ein Video laden.")
            return
        dialog = ExportDialog(self, self.current_file)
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
            QMessageBox.critical(
                self,
                "Fehler",
                "Export fehlgeschlagen.\nBitte sicherstellen, dass FFmpeg installiert ist.",
            )
            self.statusBar().showMessage("Export fehlgeschlagen.")

    def _zeige_ueber(self):
        QMessageBox.about(
            self,
            "Über VectorCut Studio",
            "<b>VectorCut Studio v2.0.0</b><br><br>"
            "Video-Editor für Windows.<br>"
            "Multi-Track-Timeline, Media-Pool, Inspector.<br><br>"
            "Videoverarbeitung: FFmpeg",
        )
