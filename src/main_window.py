import builtins
import os

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QFileDialog, QMessageBox, QLabel,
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

_APP_STYLE = """
    QMainWindow { background: #13131a; }
    QMenuBar {
        background: #16161e; color: #aaa;
        border-bottom: 1px solid #22222c; font-size: 12px;
    }
    QMenuBar::item:selected { background: #1e3a5f; color: #fff; }
    QMenu {
        background: #1a1a24; color: #ccc;
        border: 1px solid #2a2a38; font-size: 12px;
    }
    QMenu::item:selected { background: #1e3a5f; color: #fff; }
    QMenu::separator { background: #2a2a38; height: 1px; margin: 2px 0; }
    QToolBar {
        background: #16161e; border-bottom: 1px solid #22222c;
        spacing: 4px; padding: 3px 8px;
    }
    QToolButton {
        background: transparent; color: #aaa; border: none;
        border-radius: 3px; padding: 4px 10px; font-size: 12px;
    }
    QToolButton:hover { background: #1e3a5f; color: #fff; }
    QStatusBar {
        background: #0e0e14; color: #555; font-size: 11px;
        border-top: 1px solid #1e1e28;
    }
    QSplitter::handle { background: #22222c; }
    QSplitter::handle:horizontal { width: 2px; }
    QSplitter::handle:vertical   { height: 2px; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VectorCut Studio")
        self.setMinimumSize(1280, 720)
        self.resize(1600, 900)
        self.setStyleSheet(_APP_STYLE)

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

        self.statusBar().showMessage(
            "Ready — Import media to begin  |  VectorCut Studio v1.0.0"
        )

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(HeaderWidget())

        main_split = QSplitter(Qt.Orientation.Horizontal)
        main_split.setChildrenCollapsible(False)

        self._media_pool = MediaPoolWidget()
        main_split.addWidget(self._media_pool)

        centre = QWidget()
        centre.setStyleSheet("background: #111118;")
        centre_layout = QVBoxLayout(centre)
        centre_layout.setContentsMargins(0, 0, 0, 0)
        centre_layout.setSpacing(0)
        self._player = VideoPlayerWidget()
        centre_layout.addWidget(self._player)
        self._info_label = QLabel("No media loaded")
        self._info_label.setFixedHeight(22)
        self._info_label.setContentsMargins(10, 0, 10, 0)
        self._info_label.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self._info_label.setStyleSheet(
            "background: #0e0e14; color: #555; font-size: 11px;"
            "border-top: 1px solid #1e1e28;"
        )
        centre_layout.addWidget(self._info_label)
        main_split.addWidget(centre)

        self._inspector = InspectorWidget()
        self._inspector.setMinimumWidth(220)
        self._inspector.setMaximumWidth(300)
        main_split.addWidget(self._inspector)

        main_split.setSizes([220, 1000, 260])
        main_split.setStretchFactor(1, 1)

        v_split = QSplitter(Qt.Orientation.Vertical)
        v_split.setChildrenCollapsible(False)
        v_split.addWidget(main_split)

        timeline_wrap = QWidget()
        timeline_wrap.setStyleSheet("background: #13131a;")
        tw_layout = QVBoxLayout(timeline_wrap)
        tw_layout.setContentsMargins(0, 0, 0, 0)
        tw_layout.setSpacing(0)

        tl_header = QWidget()
        tl_header.setFixedHeight(26)
        tl_header.setStyleSheet(
            "background: #16161e; border-top: 1px solid #22222c;"
            "border-bottom: 1px solid #22222c;"
        )
        tl_h_layout = QHBoxLayout(tl_header)
        tl_h_layout.setContentsMargins(10, 0, 10, 0)
        tl_label = QLabel("TIMELINE")
        tl_label.setStyleSheet(
            "color: #555; font-size: 10px; font-weight: bold; letter-spacing: 1.5px;"
        )
        tl_h_layout.addWidget(tl_label)
        tl_h_layout.addStretch()
        tw_layout.addWidget(tl_header)

        self._timeline = TimelineWidget()
        self._timeline.set_timeline(self._timeline_model)
        tw_layout.addWidget(self._timeline)

        v_split.addWidget(timeline_wrap)
        v_split.setSizes([580, 240])
        v_split.setStretchFactor(0, 1)

        root.addWidget(v_split)

    def _build_menu(self):
        bar = self.menuBar()

        file_menu = bar.addMenu("File")
        self._act(file_menu, "Open...",
                  QKeySequence.StandardKey.Open, self._open)
        file_menu.addSeparator()
        self._act(file_menu, "Export / Render...", "Ctrl+E", self._export)
        file_menu.addSeparator()
        self._act(file_menu, "Quit",
                  QKeySequence.StandardKey.Quit, self.close)

        edit_menu = bar.addMenu("Edit")
        self._act(edit_menu, "Reset Timeline", "Ctrl+Shift+N",
                  self._reset_timeline)

        help_menu = bar.addMenu("Help")
        self._act(help_menu, "About VectorCut Studio", None, self._about)

    def _act(self, menu, label: str, shortcut, slot):
        a = QAction(label, self)
        if shortcut:
            a.setShortcut(shortcut)
        a.triggered.connect(slot)
        menu.addAction(a)

    def _build_toolbar(self):
        tb = self.addToolBar("Tools")
        tb.setMovable(False)
        for label, slot in [
            ("Open",   self._open),
            ("Export", self._export),
        ]:
            a = QAction(label, self)
            a.triggered.connect(slot)
            tb.addAction(a)
            tb.addSeparator()

    def _connect(self):
        self._player.position_changed.connect(self._timeline.set_playhead)
        self._player.duration_changed.connect(self._on_duration)
        self._timeline.seek_requested.connect(self._player.seek)
        self._timeline.clip_selected .connect(self._on_clip_selected)
        self._media_pool.file_added   .connect(self._on_file_added)
        self._media_pool.file_selected.connect(self._on_file_selected)

    def _on_duration(self, ms: int):
        if self._timeline_model.duration_ms == 0:
            self._timeline_model.duration_ms = ms
            self._timeline.update()

    def _on_clip_selected(self, clip_id: int):
        self._inspector.set_clip(self._timeline_model.find_clip(clip_id))

    def _on_file_added(self, path: str):
        info   = self._processor.get_info(path)
        dur_ms = int(float(info["duration_seconds"]) * 1000) if info else 0
        self._timeline_model.add_clip(
            source_path=path, track_type=TrackType.VIDEO,
            track_index=0, start_time_ms=0, duration_ms=dur_ms,
        )
        self._timeline.set_timeline(self._timeline_model)
        self._timeline.update()

    def _on_file_selected(self, path: str):
        self._current_file = path
        self._player.load(path)
        info = self._processor.get_info(path)
        if info:
            self._info_label.setText(
                f"{os.path.basename(path)}    "
                f"{info.get('width','?')}x{info.get('height','?')}  "
                f"{info.get('fps','?')} fps    "
                f"{info.get('codec','?')}    "
                f"{info.get('duration','?')}    "
                f"{info.get('size','?')}"
            )
        else:
            self._info_label.setText(os.path.basename(path))
        self.statusBar().showMessage(f"Loaded: {os.path.basename(path)}")

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Video", "",
            "Video Files (*.mp4 *.avi *.mkv *.mov *.wmv *.flv *.webm)"
            ";;All Files (*)"
        )
        if not path:
            return
        self._media_pool.add_file(path)
        self._on_file_selected(path)
        info   = self._processor.get_info(path)
        dur_ms = int(float(info["duration_seconds"]) * 1000) if info else 0
        self._timeline_model = TimelineModel()
        self._timeline_model.add_clip(
            source_path=path, track_type=TrackType.VIDEO,
            track_index=0, start_time_ms=0, duration_ms=dur_ms,
        )
        self._timeline.set_timeline(self._timeline_model)
        self._timeline.update()

    def _reset_timeline(self):
        self._timeline_model.reset()
        self._timeline.set_timeline(self._timeline_model)
        self._inspector.set_clip(None)
        self._timeline.update()
        self.statusBar().showMessage("Timeline reset.")

    def _export(self):
        if not self._current_file:
            QMessageBox.warning(self, "No Media", "Please load a video first.")
            return
        dlg = ExportDialog(self, self._current_file)
        if not dlg.exec():
            return
        cfg = dlg.get_settings()
        if not cfg["output_path"]:
            QMessageBox.warning(self, "No Output Path",
                                "Please choose an output path.")
            return
        self.statusBar().showMessage("Rendering...")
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
            QMessageBox.information(self, "Done",
                f"Render complete:\n{cfg['output_path']}")
            self.statusBar().showMessage("Render complete.")
        else:
            QMessageBox.critical(self, "Error",
                "Render failed.\nMake sure FFmpeg is installed.")
            self.statusBar().showMessage("Render failed.")

    def _about(self):
        QMessageBox.about(
            self, "About VectorCut Studio",
            "<b>VectorCut Studio v1.0.0</b><br><br>"
            "Professional video editor for Windows.<br>"
            "Transitions &middot; Color &middot; FFmpeg Render<br><br>"
            "Engine: FFmpeg"
        )
