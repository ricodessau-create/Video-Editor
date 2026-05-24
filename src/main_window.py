import os
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QDockWidget, QToolBar, QFileDialog, QMessageBox, QLabel,
    QProgressBar, QListWidget, QListWidgetItem, QInputDialog,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, pyqtSlot
from PyQt6.QtGui import QAction, QKeySequence, QIcon

from widgets.video_player import VideoPlayerWidget
from widgets.timeline_widget import TimelineWidget
from widgets.effects_panel import EffectsPanel
from widgets.export_dialog import ExportDialog
from core.video_processor import VideoProcessor
from core.project_manager import ProjectManager, Clip


class ExportWorker(QThread):
    finished = pyqtSignal(bool, str)
    progress = pyqtSignal(int, str)

    def __init__(self, processor, params):
        super().__init__()
        self.processor = processor
        self.params = params

    def run(self):
        try:
            ok = self.processor.export_video(**self.params,
                                             progress_cb=self.progress.emit)
            self.finished.emit(ok, self.params["output_path"])
        except Exception as e:
            self.finished.emit(False, str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Video Editor Pro 2.0")
        self.setMinimumSize(1280, 760)
        self.resize(1600, 950)

        self.processor = VideoProcessor()
        self.project   = ProjectManager()
        self.undo_stack: list = []
        self.redo_stack: list = []
        self._export_worker = None

        self._setup_ui()
        self._setup_menus()
        self._setup_toolbar()
        self._setup_statusbar()
        self._connect_signals()
        self._setup_shortcuts()
        self.statusBar().showMessage("Bereit — Datei öffnen oder Projekt laden.")

    # ─────────────────────────── UI AUFBAU ──────────────────────────── #

    def _setup_ui(self):
        # Zentrales Widget: Player oben, Timeline unten
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Vertical)

        self.video_player = VideoPlayerWidget()
        splitter.addWidget(self.video_player)

        self.timeline = TimelineWidget()
        splitter.addWidget(self.timeline)
        splitter.setSizes([600, 240])

        root.addWidget(splitter)

        # Effekte-Dock (rechts)
        self.effects_panel = EffectsPanel()
        fx_dock = QDockWidget("🎨 Effekte & Anpassungen", self)
        fx_dock.setWidget(self.effects_panel)
        fx_dock.setMinimumWidth(340)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, fx_dock)

        # Medien-Dock (links)
        media_dock = QDockWidget("📁 Mediathek", self)
        self.media_list = QListWidget()
        self.media_list.setDragEnabled(True)
        self.media_list.doubleClicked.connect(self._on_media_double_click)
        media_dock.setWidget(self.media_list)
        media_dock.setMinimumWidth(220)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, media_dock)

        self.fx_dock    = fx_dock
        self.media_dock = media_dock

    def _setup_menus(self):
        mb = self.menuBar()

        # DATEI
        m = mb.addMenu("Datei")
        self._act(m, "Medien importieren …", "Ctrl+I",   self.import_media)
        self._act(m, "Projekt öffnen …",     "Ctrl+O",   self.open_project)
        self._act(m, "Projekt speichern",     "Ctrl+S",   self.save_project)
        self._act(m, "Projekt speichern unter …", "Ctrl+Shift+S", self.save_project_as)
        m.addSeparator()
        self._act(m, "Exportieren …",         "Ctrl+E",   self.exportieren)
        m.addSeparator()
        self._act(m, "Beenden",               "Ctrl+Q",   self.close)

        # BEARBEITEN
        m = mb.addMenu("Bearbeiten")
        self._act(m, "Rückgängig",    "Ctrl+Z",       self.undo)
        self._act(m, "Wiederholen",   "Ctrl+Y",       self.redo)
        m.addSeparator()
        self._act(m, "An Abspielkopf trennen",  "Ctrl+K", self.split_at_playhead)
        self._act(m, "Ausgewählten Clip löschen","Delete", self.delete_selected)
        self._act(m, "Alle löschen",  "Ctrl+Shift+Delete", self.clear_timeline)
        m.addSeparator()
        self._act(m, "Marker setzen", "M",             self.add_marker)
        self._act(m, "Alle Marker löschen", None,      self.timeline.clear_markers)

        # ANSICHT
        m = mb.addMenu("Ansicht")
        self._act(m, "Timeline zoom +",  "Ctrl++",    lambda: self.timeline.zoom(1.3))
        self._act(m, "Timeline zoom −",  "Ctrl+-",    lambda: self.timeline.zoom(0.77))
        self._act(m, "Timeline anpassen","Ctrl+0",     self.timeline.fit_to_view)
        m.addSeparator()
        self._act(m, "Effekte-Panel",    None, lambda: self.fx_dock.setVisible(not self.fx_dock.isVisible()))
        self._act(m, "Mediathek",        None, lambda: self.media_dock.setVisible(not self.media_dock.isVisible()))

        # VIDEO
        m = mb.addMenu("Video")
        self._act(m, "Drehen 90° im Uhrzeigersinn",   None, lambda: self._quick_fx("rotate", 90))
        self._act(m, "Drehen 90° gegen Uhrzeigersinn",None, lambda: self._quick_fx("rotate", 270))
        self._act(m, "Horizontal spiegeln",            None, lambda: self._toggle_fx("flip_h"))
        self._act(m, "Vertikal spiegeln",              None, lambda: self._toggle_fx("flip_v"))
        m.addSeparator()
        self._act(m, "Schwarzweiß",     None, lambda: self._toggle_fx("grayscale"))
        self._act(m, "Vintage-Look",    None, lambda: self._toggle_fx("vintage"))
        self._act(m, "Stabilisieren",   None, self._stabilize)

        # AUDIO
        m = mb.addMenu("Audio")
        self._act(m, "Stumm schalten",     None, lambda: self._toggle_fx("mute"))
        self._act(m, "Audio normalisieren",None, lambda: self._toggle_fx("normalize"))
        self._act(m, "Audio extrahieren …",None, self.extract_audio)

        # HILFE
        m = mb.addMenu("Hilfe")
        self._act(m, "Tastenkürzel",   None, self._show_shortcuts)
        self._act(m, "Über …",         None, self._show_about)

    def _act(self, menu, name, shortcut, slot):
        a = QAction(name, self)
        if shortcut:
            a.setShortcut(shortcut)
        a.triggered.connect(slot)
        menu.addAction(a)
        return a

    def _setup_toolbar(self):
        tb = self.addToolBar("Werkzeuge")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        tb.setStyleSheet("QToolBar{padding:3px 6px;spacing:4px;background:#2a2a2a;border-bottom:1px solid #3a3a3a}")

        for label, tip, slot in [
            ("📂 Importieren",   "Medien importieren (Ctrl+I)",    self.import_media),
            ("✂ Trennen",       "An Abspielkopf trennen (Ctrl+K)", self.split_at_playhead),
            ("🗑 Löschen",       "Ausgewählten Clip löschen (Del)", self.delete_selected),
            ("↩ Undo",          "Rückgängig (Ctrl+Z)",             self.undo),
            ("↪ Redo",          "Wiederholen (Ctrl+Y)",             self.redo),
            ("🎨 Effekte",       "Effekte-Panel",                   lambda: self.fx_dock.setVisible(True)),
            ("💾 Exportieren",   "Exportieren (Ctrl+E)",            self.exportieren),
        ]:
            a = QAction(label, self)
            a.setToolTip(tip)
            a.triggered.connect(slot)
            tb.addAction(a)
        tb.addSeparator()
        tb.addWidget(QLabel("  Zoom: "))
        for lbl, fn in [("−", lambda: self.timeline.zoom(0.77)),
                        ("+", lambda: self.timeline.zoom(1.3)),
                        ("↔", self.timeline.fit_to_view)]:
            a = QAction(lbl, self)
            a.triggered.connect(fn)
            tb.addAction(a)

    def _setup_statusbar(self):
        sb = self.statusBar()
        self.status_label   = QLabel("Bereit")
        self.progress_bar   = QProgressBar()
        self.progress_bar.setFixedWidth(220)
        self.progress_bar.setVisible(False)
        self.hw_label       = QLabel()
        sb.addWidget(self.status_label)
        sb.addPermanentWidget(self.progress_bar)
        sb.addPermanentWidget(self.hw_label)

        hw = self.processor.detect_hardware()
        self.hw_label.setText(f"  HW: {hw}  ")
        self.hw_label.setStyleSheet("color:#888;font-size:10px")

    def _setup_shortcuts(self):
        from PyQt6.QtGui import QShortcut
        for key, fn in [
            ("Space",  self.video_player.toggle_play),
            ("J",      lambda: self.video_player.set_speed(0.5)),
            ("K",      self.video_player.stop_playback),
            ("L",      lambda: self.video_player.set_speed(2.0)),
            ("Left",   self.video_player.frame_back),
            ("Right",  self.video_player.frame_forward),
            ("I",      self.video_player.set_in_point),
            ("O",      self.video_player.set_out_point),
            ("M",      self.add_marker),
            ("Delete", self.delete_selected),
        ]:
            QShortcut(key, self).activated.connect(fn)

    # ─────────────────────────── SIGNALE ─────────────────────────────── #

    def _connect_signals(self):
        self.video_player.position_changed.connect(self.timeline.set_playhead)
        self.video_player.duration_changed.connect(self.timeline.set_duration)
        self.timeline.seek_requested.connect(self.video_player.seek)
        self.timeline.clip_selected.connect(self._on_clip_selected)
        self.effects_panel.effects_changed.connect(self._on_effects_changed)

    # ─────────────────────────── AKTIONEN ────────────────────────────── #

    def import_media(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Medien importieren", "",
            "Videodateien (*.mp4 *.avi *.mkv *.mov *.wmv *.flv *.webm *.m4v *.ts *.mts);;"
            "Audiodateien (*.mp3 *.aac *.wav *.flac *.ogg *.m4a);;"
            "Alle Dateien (*)"
        )
        for path in paths:
            if path in [self.media_list.item(i).data(Qt.ItemDataRole.UserRole)
                        for i in range(self.media_list.count())]:
                continue
            info = self.processor.get_video_info(path)
            label = f"{'🎵' if path.endswith(('.mp3','.aac','.wav','.flac','.ogg','.m4a')) else '🎬'}  {os.path.basename(path)}"
            if info:
                label += f"  [{info.get('duration','?')}]"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setToolTip(path)
            self.media_list.addItem(item)

    def _on_media_double_click(self, index):
        item = self.media_list.item(index.row())
        if item:
            path = item.data(Qt.ItemDataRole.UserRole)
            self._add_to_timeline(path)

    def _add_to_timeline(self, path: str):
        info = self.processor.get_video_info(path)
        if not info:
            QMessageBox.warning(self, "Fehler", f"Datei konnte nicht gelesen werden:\n{path}")
            return
        dur = float(info.get("duration_seconds", 0))
        clip = Clip(
            file_path=path,
            track_index=0,
            track_type="video",
            timeline_start=self.timeline.get_end_time(),
            timeline_end=self.timeline.get_end_time() + dur,
            source_start=0.0,
            source_end=dur,
        )
        self.timeline.add_clip(clip)
        self.video_player.load_video(path)

        self._update_info(path, info)
        self.status_label.setText(f"Hinzugefügt: {os.path.basename(path)}")
        self.project.add_clip(clip)

    def _update_info(self, path, info):
        self.status_label.setText(
            f"{os.path.basename(path)}  |  "
            f"{info.get('duration','?')}  |  "
            f"{info.get('width','?')}×{info.get('height','?')}  |  "
            f"{info.get('fps','?')} fps  |  "
            f"{info.get('codec','?')}"
        )

    def split_at_playhead(self):
        pos = self.video_player.get_position() / 1000.0
        self.timeline.split_at(pos)
        self.status_label.setText(f"Trennung bei {pos:.3f}s")

    def delete_selected(self):
        self.timeline.delete_selected()

    def clear_timeline(self):
        if QMessageBox.question(self, "Timeline leeren",
                                "Alle Clips von der Timeline entfernen?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                                ) == QMessageBox.StandardButton.Yes:
            self.timeline.clear_all()

    def add_marker(self):
        pos = self.video_player.get_position() / 1000.0
        label, ok = QInputDialog.getText(self, "Marker", "Marker-Bezeichnung:", text=f"M {pos:.1f}s")
        if ok:
            self.timeline.add_marker(pos, label)
            self.status_label.setText(f"Marker gesetzt: {label}")

    def undo(self):
        if self.undo_stack:
            action = self.undo_stack.pop()
            action.undo()
            self.redo_stack.append(action)
            self.status_label.setText("Rückgängig gemacht.")

    def redo(self):
        if self.redo_stack:
            action = self.redo_stack.pop()
            action.redo()
            self.undo_stack.append(action)
            self.status_label.setText("Wiederholt.")

    def _quick_fx(self, key, value):
        clip = self.timeline.get_selected_clip()
        if clip:
            clip.effects[key] = value
            self.effects_panel.load_effects(clip.effects)

    def _toggle_fx(self, key):
        clip = self.timeline.get_selected_clip()
        if clip:
            clip.effects[key] = not clip.effects.get(key, False)
            self.effects_panel.load_effects(clip.effects)

    def _stabilize(self):
        clip = self.timeline.get_selected_clip()
        if not clip:
            QMessageBox.warning(self, "Kein Clip", "Bitte erst einen Clip auswählen.")
            return
        clip.effects["stabilize"] = True
        QMessageBox.information(self, "Stabilisierung", "Stabilisierung wird beim Export angewendet (benötigt libvidstab).")

    def extract_audio(self):
        clip = self.timeline.get_selected_clip()
        src = clip.file_path if clip else None
        if not src:
            paths, _ = QFileDialog.getOpenFileNames(self, "Video wählen", "", "Videodateien (*)")
            if paths:
                src = paths[0]
        if not src:
            return
        out, _ = QFileDialog.getSaveFileName(self, "Audio speichern", "audio.mp3",
                                             "MP3 (*.mp3);;AAC (*.aac);;WAV (*.wav);;FLAC (*.flac)")
        if out:
            ok = self.processor.extract_audio(src, out)
            msg = f"Audio extrahiert:\n{out}" if ok else "Extraktion fehlgeschlagen."
            (QMessageBox.information if ok else QMessageBox.critical)(self, "Audio-Extraktion", msg)

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Projekt öffnen", "", "Videoprojekt (*.vep)")
        if path:
            clips = self.project.load(path)
            self.timeline.clear_all()
            for clip in clips:
                self.timeline.add_clip(clip)
            self.status_label.setText(f"Projekt geladen: {path}")

    def save_project(self):
        if self.project.file_path:
            self.project.save(self.project.file_path, self.timeline.get_clips())
            self.status_label.setText("Projekt gespeichert.")
        else:
            self.save_project_as()

    def save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(self, "Projekt speichern", "mein_projekt.vep",
                                              "Videoprojekt (*.vep)")
        if path:
            self.project.save(path, self.timeline.get_clips())
            self.status_label.setText(f"Gespeichert: {path}")

    def exportieren(self):
        clips = self.timeline.get_clips()
        if not clips:
            QMessageBox.warning(self, "Timeline leer", "Bitte erst Clips zur Timeline hinzufügen.")
            return
        dialog = ExportDialog(self, clips, self.processor)
        if not dialog.exec():
            return
        cfg = dialog.get_config()
        if not cfg.get("output_path"):
            QMessageBox.warning(self, "Kein Pfad", "Bitte Ausgabepfad wählen.")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Exportiere …")

        self._export_worker = ExportWorker(self.processor, cfg)
        self._export_worker.progress.connect(lambda v, m: (
            self.progress_bar.setValue(v), self.status_label.setText(m)))
        self._export_worker.finished.connect(self._on_export_finished)
        self._export_worker.start()

    @pyqtSlot(bool, str)
    def _on_export_finished(self, ok, path):
        self.progress_bar.setVisible(False)
        if ok:
            QMessageBox.information(self, "Export erfolgreich", f"Video gespeichert:\n{path}")
            self.status_label.setText("Export abgeschlossen ✓")
        else:
            QMessageBox.critical(self, "Export fehlgeschlagen",
                                 f"Fehler beim Export.\nFFmpeg muss installiert sein.\n{path}")
            self.status_label.setText("Export fehlgeschlagen ✗")

    @pyqtSlot(object)
    def _on_clip_selected(self, clip):
        if clip:
            self.effects_panel.load_effects(clip.effects)
            self.status_label.setText(f"Clip: {os.path.basename(clip.file_path)}")

    @pyqtSlot(dict)
    def _on_effects_changed(self, effects):
        clip = self.timeline.get_selected_clip()
        if clip:
            clip.effects = effects

    def _show_shortcuts(self):
        QMessageBox.information(self, "Tastenkürzel",
            "Space     — Abspielen / Pausieren\n"
            "J         — Langsam rückwärts\n"
            "K         — Stopp\n"
            "L         — Schnell vorwärts\n"
            "← / →     — Frame zurück / vor\n"
            "I / O     — In- / Out-Punkt\n"
            "M         — Marker setzen\n"
            "Ctrl+K    — An Abspielkopf trennen\n"
            "Delete    — Ausgewählten Clip löschen\n"
            "Ctrl+Z    — Rückgängig\n"
            "Ctrl+Y    — Wiederholen\n"
            "Ctrl+I    — Medien importieren\n"
            "Ctrl+E    — Exportieren\n"
            "Ctrl+S    — Projekt speichern\n"
            "Ctrl++ /− — Timeline zoomen\n"
            "Ctrl+0    — Timeline anpassen\n"
        )

    def _show_about(self):
        QMessageBox.about(self, "Über Video Editor Pro",
            "<b>Video Editor Pro 2.0</b><br><br>"
            "Professional Video Editor für Windows<br>"
            "Entwickelt mit Python 3 + PyQt6 + FFmpeg<br><br>"
            "Features: Multi-Track Timeline, Farbkorrektur,<br>"
            "Effekte, Hardware-Beschleunigung, Projektspeicherung")
