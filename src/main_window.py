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
    QMainWindow { background: #0f0f16; }
    QMenuBar {
        background: #13131c; color: #909090;
        border-bottom: 1px solid #1e1e2a; font-size: 12px;
    }
    QMenuBar::item:selected { background: #1a3258; color: #fff; }
    QMenu {
        background: #15151e; color: #c0c0c0;
        border: 1px solid #252530; font-size: 12px;
    }
    QMenu::item:selected { background: #1a3258; color: #fff; }
    QMenu::separator { background: #252530; height: 1px; margin: 3px 0; }
    QToolBar {
        background: #13131c; border-bottom: 1px solid #1e1e2a;
        spacing: 2px; padding: 3px 10px;
    }
    QToolButton {
        background: transparent; color: #808090; border: none;
        border-radius: 3px; padding: 5px 12px; font-size: 12px;
    }
    QToolButton:hover { background: #1a3258; color: #ccc; }
    QStatusBar {
        background: #0a0a10; color: #40405a; font-size: 11px;
        border-top: 1px solid #18181f;
    }
    QSplitter::handle { background: #18181f; }
    QSplitter::handle:horizontal { width: 1px; }
    QSplitter::handle:vertical   { height: 1px; }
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
            "Ready — Import media to begin   |   "
            "Drag clips to move   |   "
            "Drag edges to trim   |   "
            "S = Split at playhead   |   "
            "Right-click clip for options"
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
        centre.setStyleSheet("background: #0c0c12;")
        centre_layout = QVBoxLayout(centre)
        centre_layout.setContentsMargins(0, 0, 0, 0)
        centre_layout.setSpacing(0)
        self._player = VideoPlayerWidget()
        centre_layout.addWidget(self._player)
        self._info_label = QLabel("No media loaded")
        self._info_label.setFixedHeight(20)
        self._info_label.setContentsMargins(10, 0, 10, 0)
        self._info_label.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self._info_label.setStyleSheet(
            "background: #0a0a10; color: #40405a; font-size: 11px;"
            "border-top: 1px solid #18181f;"
        )
        centre_layout.addWidget(self._info_label)
        main_split.addWidget(centre)

        self._inspector = InspectorWidget()
        self._inspector.setMinimumWidth(220)
        self._inspector.setMaximumWidth(290)
        main_split.addWidget(self._inspector)

        main_split.setSizes([220, 1060, 250])
        main_split.setStretchFactor(1, 1)

        v_split = QSplitter(Qt.Orientation.Vertical)
        v_split.setChildrenCollapsible(False)
        v_split.addWidget(main_split)

        timeline_wrap = QWidget()
        timeline_wrap.setStyleSheet("background: #0f0f16;")
        tw_layout = QVBoxLayout(timeline_wrap)
        tw_layout.setContentsMargins(0, 0, 0, 0)
        tw_layout.setSpacing(0)

        tl_header = QWidget()
        tl_header.setFixedHeight(24)
        tl_header.setStyleSheet(
            "background: #13131c; border-top: 1px solid #1e1e2a;"
            "border-bottom: 1px solid #1e1e2a;"
        )
        tl_h_layout = QHBoxLayout(tl_header)
        tl_h_layout.setContentsMargins(12, 0, 12, 0)
        tl_lbl = QLabel("TIMELINE")
        tl_lbl.setStyleSheet(
            "color: #40405a; font-size: 9px; font-weight: bold; letter-spacing: 2px;"
        )
        tl_h_layout.addWidget(tl_lbl)
        tl_h_layout.addStretch()
        tw_layout.addWidget(tl_header)

        self._timeline = TimelineWidget()
        self._timeline.set_timeline(self._timeline_model)
        self._timeline.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        tw_layout.addWidget(self._timeline)

        v_split.addWidget(timeline_wrap)
        v_split.setSizes([580, 260])
        v_split.setStretchFactor(0, 1)

        root.addWidget(v_split)

    def _build_menu(self):
        bar = self.menuBar()

        fm = bar.addMenu("File")
        self._act(fm, "Open...",            QKeySequence.StandardKey.Open, self._open)
        fm.addSeparator()
        self._act(fm, "Export / Render...", "Ctrl+E", self._export)
        fm.addSeparator()
        self._act(fm, "Quit",               QKeySequence.StandardKey.Quit, self.close)

        em = bar.addMenu("Edit")
        self._act(em, "Reset Timeline",     "Ctrl+Shift+N", self._reset_timeline)

        hm = bar.addMenu("Help")
        self._act(hm, "About VectorCut Studio", None, self._about)

    def _act(self, menu, label: str, shortcut, slot):
        a = QAction(label, self)
        if shortcut:
            a.setShortcut(shortcut)
        a.triggered.connect(slot)
        menu.addAction(a)

    def _build_toolbar(self):
        tb = self.addToolBar("Tools")
        tb.setMovable(False)
        for label, slot in [("Open", self._open), ("Export", self._export)]:
            a = QAction(label, self)
            a.triggered.connect(slot)
            tb.addAction(a)
            tb.addSeparator()

    def _connect(self):
        self._player.position_changed.connect(self._timeline.set_playhead)
        self._player.duration_changed.connect(self._on_duration)
        self._timeline.seek_requested.connect(self._player.seek)
        self._timeline.clip_selected .connect(self._on_clip_selected)
        self._timeline.clip_moved    .connect(self._timeline.update)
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
            start_time   = cfg["start_time"],
            end_time     = cfg["end_time"],
            fmt          = cfg["fmt"],
            quality      = cfg["quality"],
            effects      = cfg["effects"],
            transition   = cfg["transition"],
            fps          = cfg["fps"],
            width        = cfg["width"],
            height       = cfg["height"],
            bitrate_kbps = cfg["bitrate_kbps"],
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
