"""
Main application window.
Wires together all widgets; delegates logic to VideoProcessor.
"""
import builtins
import os

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QSplitter,
    QFileDialog, QMessageBox, QLabel,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QKeySequence, QIcon

from core.models import TimelineModel, TrackType
from core.video_processor import VideoProcessor
from widgets.header_widget import HeaderWidget
from widgets.media_pool_widget import MediaPoolWidget
from widgets.video_player import VideoPlayerWidget
from widgets.inspector_widget import InspectorWidget
from widgets.timeline_widget import TimelineWidget
from widgets.export_dialog import ExportDialog


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VectorCut Studio")
        self.setMinimumSize(1280, 720)
        self.resize(1440, 860)

        icon_path = builtins.resource_path("assets/icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self._processor      = VideoProcessor()
        self._timeline_model = TimelineModel()
        self._current_file: str | None = None

        self._build_ui()
        self._build_menu()
        self._build_toolbar()
        self._connect()

        self.statusBar().showMessage("Bereit — Medien importieren, um zu beginnen.")

    # ------------------------------------------------------------------
    # UI layout
    # ------------------------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header banner
        root.addWidget(HeaderWidget())

        v_split = QSplitter(Qt.Orientation.Vertical)

        # Top row: media-pool | player | inspector
        h_split = QSplitter(Qt.Orientation.Horizontal)

        self._media_pool = MediaPoolWidget()
        self._media_pool.setMinimumWidth(200)
        h_split.addWidget(self._media_pool)

        player_wrap = QWidget()
        pw_layout   = QVBoxLayout(player_wrap)
        pw_layout.setContentsMargins(6, 6, 6, 6)
        pw_layout.setSpacing(4)
        self._player = VideoPlayerWidget()
        pw_layout.addWidget(self._player)
        self._info_label = QLabel("Kein Video geladen.")
        self._info_label.setWordWrap(True)
        self._info_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._info_label.setStyleSheet("color: #aaa; padding: 4px;")
        pw_layout.addWidget(self._info_label)
        h_split.addWidget(player_wrap)

        self._inspector = InspectorWidget()
        self._inspector.setMinimumWidth(230)
        self._inspector.setMaximumWidth(320)
        h_split.addWidget(self._inspector)
        h_split.setSizes([240, 820, 260])

        v_split.addWidget(h_split)

        self._timeline = TimelineWidget()
        self._timeline.set_timeline(self._timeline_model)
        v_split.addWidget(self._timeline)
        v_split.setSizes([560, 220])

        root.addWidget(v_split)

    # ------------------------------------------------------------------
    # Menu
    # ------------------------------------------------------------------
    def _build_menu(self):
        bar = self.menuBar()

        datei = bar.addMenu("Datei")
        self._act(datei, "Oeffnen ...",           QKeySequence.StandardKey.Open, self._open)
        datei.addSeparator()
        self._act(datei, "Exportieren ...",        "Ctrl+E",                      self._export)
        datei.addSeparator()
        self._act(datei, "Beenden",                QKeySequence.StandardKey.Quit, self.close)

        edit = bar.addMenu("Bearbeiten")
        self._act(edit,  "Timeline zuruecksetzen", "Ctrl+Shift+N", self._reset_timeline)

        hilfe = bar.addMenu("Hilfe")
        self._act(hilfe, "Ueber VectorCut Studio", None, self._about)

    def _act(self, menu, label: str, shortcut, slot):
        a = QAction(label, self)
        if shortcut:
            a.setShortcut(shortcut)
        a.triggered.connect(slot)
        menu.addAction(a)

    # ------------------------------------------------------------------
    # Toolbar
    # ------------------------------------------------------------------
    def _build_toolbar(self):
        tb = self.addToolBar("Werkzeuge")
        tb.setMovable(False)
        tb.setStyleSheet("QToolBar { spacing: 4px; padding: 2px; }")
        for label, slot in [
            ("Oeffnen",      self._open),
            ("Exportieren",  self._export),
        ]:
            a = QAction(label, self)
            a.triggered.connect(slot)
            tb.addAction(a)
            tb.addSeparator()

    # ------------------------------------------------------------------
    # Signal wiring
    # ------------------------------------------------------------------
    def _connect(self):
        self._player.position_changed.connect(self._timeline.set_playhead)
        self._player.duration_changed.connect(self._on_duration)
        self._timeline.seek_requested.connect(self._player.seek)
        self._timeline.clip_selected .connect(self._on_clip_selected)
        self._media_pool.file_added   .connect(self._on_file_added)
        self._media_pool.file_selected.connect(self._on_file_selected)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------
    def _on_duration(self, ms: int):
        if self._timeline_model.duration_ms == 0:
            self._timeline_model.duration_ms = ms
            self._timeline.update()

    def _on_clip_selected(self, clip_id: int):
        clip = self._timeline_model.find_clip(clip_id)
        self._inspector.set_clip(clip)

    def _on_file_added(self, path: str):
        info   = self._processor.get_info(path)
        dur_ms = int(float(info["duration_seconds"]) * 1000) if info else 0
        self._timeline_model.add_clip(
            source_path=path,
            track_type=TrackType.VIDEO,
            track_index=0,
            start_time_ms=0,
            duration_ms=dur_ms,
        )
        self._timeline.set_timeline(self._timeline_model)
        self._timeline.update()

    def _on_file_selected(self, path: str):
        self._current_file = path
        self._player.load(path)
        info = self._processor.get_info(path)
        if info:
            self._info_label.setText(
                f"<b>{os.path.basename(path)}</b><br>"
                f"Dauer: {info.get('duration', '?')}  |  "
                f"{info.get('width', '?')}x{info.get('height', '?')}  |  "
                f"Codec: {info.get('codec', '?')}  |  "
                f"FPS: {info.get('fps', '?')}<br>"
                f"Format: {info.get('format', '?')}  |  "
                f"Groesse: {info.get('size', '?')}"
            )
        else:
            self._info_label.setText(os.path.basename(path))
        self.statusBar().showMessage(f"Geladen: {os.path.basename(path)}")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Video oeffnen", "",
            "Videodateien (*.mp4 *.avi *.mkv *.mov *.wmv *.flv *.webm)"
            ";;Alle Dateien (*)"
        )
        if not path:
            return
        self._media_pool.add_file(path)
        self._on_file_selected(path)
        info   = self._processor.get_info(path)
        dur_ms = int(float(info["duration_seconds"]) * 1000) if info else 0
        self._timeline_model = TimelineModel()
        self._timeline_model.add_clip(
            source_path=path,
            track_type=TrackType.VIDEO,
            track_index=0,
            start_time_ms=0,
            duration_ms=dur_ms,
        )
        self._timeline.set_timeline(self._timeline_model)
        self._timeline.update()

    def _reset_timeline(self):
        self._timeline_model.reset()
        self._timeline.set_timeline(self._timeline_model)
        self._inspector.set_clip(None)
        self._timeline.update()
        self.statusBar().showMessage("Timeline zurueckgesetzt.")

    def _export(self):
        if not self._current_file:
            QMessageBox.warning(self, "Kein Video", "Bitte zuerst ein Video laden.")
            return
        dlg = ExportDialog(self, self._current_file)
        if not dlg.exec():
            return
        cfg = dlg.get_settings()
        if not cfg["output_path"]:
            QMessageBox.warning(self, "Fehlender Pfad", "Bitte einen Ausgabepfad angeben.")
            return
        self.statusBar().showMessage("Exportiere ...")
        ok = self._processor.export(
            self._current_file,
            cfg["output_path"],
            start_time = cfg["start_time"],
            end_time   = cfg["end_time"],
            fmt        = cfg["fmt"],
            quality    = cfg["quality"],
            effects    = cfg["effects"],
            transition = cfg["transition"],
        )
        if ok:
            QMessageBox.information(
                self, "Erfolg",
                f"Export abgeschlossen:\n{cfg['output_path']}"
            )
            self.statusBar().showMessage("Export erfolgreich.")
        else:
            QMessageBox.critical(
                self, "Fehler",
                "Export fehlgeschlagen.\n"
                "Bitte sicherstellen, dass FFmpeg installiert ist."
            )
            self.statusBar().showMessage("Export fehlgeschlagen.")

    def _about(self):
        QMessageBox.about(
            self, "Ueber VectorCut Studio",
            "<b>VectorCut Studio v1.0.0</b><br><br>"
            "Multi-Track Video-Editor fuer Windows.<br>"
            "Transitions - Effekte - FFmpeg-Export<br><br>"
            "Engine: FFmpeg"
        )
