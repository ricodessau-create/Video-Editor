import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox,
    QComboBox, QLineEdit, QPushButton, QFileDialog,
    QSpinBox, QDoubleSpinBox, QCheckBox, QLabel,
    QTabWidget, QWidget, QSlider,
)
from PyQt6.QtCore import Qt


FORMATS = {
    "MP4 — H.264 (empfohlen)":      ("mp4",  "libx264"),
    "MP4 — H.265 / HEVC":           ("mp4",  "libx265"),
    "MKV — H.264":                   ("mkv",  "libx264"),
    "MKV — H.265 / HEVC":           ("mkv",  "libx265"),
    "WebM — VP9":                    ("webm", "libvpx-vp9"),
    "WebM — AV1":                    ("webm", "libaom-av1"),
    "AVI":                           ("avi",  "libx264"),
    "MOV":                           ("mov",  "libx264"),
    "GIF (stummgeschaltet)":         ("gif",  "gif"),
    "MP3 (nur Audio)":               ("mp3",  "libmp3lame"),
    "AAC (nur Audio)":               ("aac",  "aac"),
    "WAV (nur Audio, verlustfrei)":  ("wav",  "pcm_s16le"),
    "FLAC (nur Audio, verlustfrei)": ("flac", "flac"),
}

RESOLUTION_PRESETS = {
    "Original":         (0,    0),
    "3840×2160 (4K)":  (3840, 2160),
    "2560×1440 (QHD)": (2560, 1440),
    "1920×1080 (FHD)": (1920, 1080),
    "1280×720 (HD)":   (1280, 720),
    "854×480":          (854,  480),
    "640×360":          (640,  360),
    "Benutzerdefiniert":(0,    0),
}


class ExportDialog(QDialog):
    def __init__(self, parent, clips, processor):
        super().__init__(parent)
        self.clips     = clips
        self.processor = processor
        self.setWindowTitle("Video exportieren")
        self.setMinimumWidth(580)
        self.setModal(True)
        self._hw = processor.detect_hardware()
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        tabs = QTabWidget()
        tabs.addTab(self._tab_basis(),     "Basis")
        tabs.addTab(self._tab_video(),     "Video")
        tabs.addTab(self._tab_audio(),     "Audio")
        tabs.addTab(self._tab_erweitert(), "Erweitert")
        root.addWidget(tabs)

        # Ausgabedatei
        grp_out = QGroupBox("Ausgabedatei")
        h = QHBoxLayout(grp_out)
        self.le_output = QLineEdit()
        self.le_output.setPlaceholderText("Speicherort wählen …")
        h.addWidget(self.le_output)
        btn = QPushButton("…"); btn.setFixedWidth(30)
        btn.clicked.connect(self._browse)
        h.addWidget(btn)
        root.addWidget(grp_out)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ab = QPushButton("Abbrechen"); ab.clicked.connect(self.reject)
        ex = QPushButton("  🚀 Exportieren  ")
        ex.setDefault(True)
        ex.setStyleSheet("background:#2a82da;color:#fff;font-weight:bold;padding:7px 20px;border-radius:4px")
        ex.clicked.connect(self.accept)
        btn_row.addWidget(ab); btn_row.addWidget(ex)
        root.addLayout(btn_row)

    def _tab_basis(self) -> QWidget:
        w = QWidget(); form = QFormLayout(w); form.setSpacing(10)

        self.cmb_format = QComboBox()
        self.cmb_format.addItems(FORMATS.keys())
        self.cmb_format.currentTextChanged.connect(self._on_format_change)
        form.addRow("Format:", self.cmb_format)

        self.cmb_resolution = QComboBox()
        self.cmb_resolution.addItems(RESOLUTION_PRESETS.keys())
        self.cmb_resolution.setCurrentText("1920×1080 (FHD)")
        self.cmb_resolution.currentTextChanged.connect(self._on_resolution)
        form.addRow("Auflösung:", self.cmb_resolution)

        res_row = QHBoxLayout()
        self.sp_res_w = QSpinBox(); self.sp_res_w.setRange(0,9999); self.sp_res_w.setValue(1920); self.sp_res_w.setPrefix("B: ")
        self.sp_res_h = QSpinBox(); self.sp_res_h.setRange(0,9999); self.sp_res_h.setValue(1080); self.sp_res_h.setPrefix("H: ")
        res_row.addWidget(self.sp_res_w); res_row.addWidget(self.sp_res_h)
        form.addRow("Benutzerdefiniert:", res_row)

        self.cmb_fps = QComboBox()
        self.cmb_fps.addItems(["Original","24","25","30","50","60","120"])
        self.cmb_fps.setCurrentText("30")
        form.addRow("Bildrate (fps):", self.cmb_fps)

        self.le_hw = QLabel(f"HW-Beschleunigung: {self._hw}")
        self.le_hw.setStyleSheet("color:#888;font-size:10px")
        form.addRow("", self.le_hw)

        return w

    def _tab_video(self) -> QWidget:
        w = QWidget(); form = QFormLayout(w); form.setSpacing(10)

        self.cmb_quality_mode = QComboBox()
        self.cmb_quality_mode.addItems(["CRF (Qualitätsbasiert)", "Bitrate (Zielgröße)"])
        self.cmb_quality_mode.currentTextChanged.connect(self._on_qmode)
        form.addRow("Encoder-Modus:", self.cmb_quality_mode)

        self.sl_crf = QSlider(Qt.Orientation.Horizontal)
        self.sl_crf.setRange(0, 51); self.sl_crf.setValue(23)
        self.lbl_crf = QLabel("CRF: 23  (18=Top · 28=Klein)")
        self.sl_crf.valueChanged.connect(lambda v: self.lbl_crf.setText(f"CRF: {v}  (18=Top · 28=Klein)"))
        form.addRow(self.lbl_crf, self.sl_crf)

        self.sp_bitrate = QSpinBox()
        self.sp_bitrate.setRange(100, 80000); self.sp_bitrate.setValue(5000)
        self.sp_bitrate.setSuffix(" kbps"); self.sp_bitrate.setVisible(False)
        form.addRow("Video-Bitrate:", self.sp_bitrate)

        self.cmb_preset = QComboBox()
        self.cmb_preset.addItems(["ultrafast","superfast","veryfast","faster",
                                   "fast","medium","slow","slower","veryslow"])
        self.cmb_preset.setCurrentText("medium")
        form.addRow("Encoder-Preset:", self.cmb_preset)

        self.cb_hw_enc = QCheckBox("Hardware-Encoding verwenden (wenn verfügbar)")
        self.cb_hw_enc.setChecked(self._hw != "Software (CPU)")
        form.addRow("", self.cb_hw_enc)

        self.cb_two_pass = QCheckBox("Zwei-Durchgang-Encoding (bessere Qualität)")
        form.addRow("", self.cb_two_pass)

        return w

    def _tab_audio(self) -> QWidget:
        w = QWidget(); form = QFormLayout(w); form.setSpacing(10)

        self.cmb_acodec = QComboBox()
        self.cmb_acodec.addItems(["AAC","MP3","Opus","FLAC","PCM (WAV)","Kopieren"])
        form.addRow("Audio-Codec:", self.cmb_acodec)

        self.sp_abitrate = QSpinBox(); self.sp_abitrate.setRange(64, 512)
        self.sp_abitrate.setValue(192); self.sp_abitrate.setSuffix(" kbps")
        form.addRow("Audio-Bitrate:", self.sp_abitrate)

        self.cmb_arate = QComboBox()
        self.cmb_arate.addItems(["Original","44100","48000","96000"])
        self.cmb_arate.setCurrentText("48000")
        form.addRow("Samplerate:", self.cmb_arate)

        self.cmb_channels = QComboBox()
        self.cmb_channels.addItems(["Stereo (2ch)","Mono (1ch)","5.1 (6ch)"])
        form.addRow("Kanäle:", self.cmb_channels)

        self.cb_no_audio = QCheckBox("Kein Audio (Video stumm exportieren)")
        form.addRow("", self.cb_no_audio)

        return w

    def _tab_erweitert(self) -> QWidget:
        w = QWidget(); form = QFormLayout(w); form.setSpacing(10)

        self.dsp_start = QDoubleSpinBox(); self.dsp_start.setRange(0,99999); self.dsp_start.setSuffix(" s")
        self.dsp_end   = QDoubleSpinBox(); self.dsp_end.setRange(0,99999);   self.dsp_end.setSuffix(" s")
        form.addRow("Export ab (s):", self.dsp_start)
        form.addRow("Export bis (s):", self.dsp_end)

        self.cb_fast_start = QCheckBox("Web-optimiert (FastStart / Moov-Atom vorne)")
        self.cb_fast_start.setChecked(True)
        form.addRow("", self.cb_fast_start)

        self.le_meta_title  = QLineEdit(); form.addRow("Titel:", self.le_meta_title)
        self.le_meta_author = QLineEdit(); form.addRow("Autor:", self.le_meta_author)

        return w

    def _browse(self):
        fmt_key  = self.cmb_format.currentText()
        ext, _   = FORMATS.get(fmt_key, ("mp4",""))
        path, _  = QFileDialog.getSaveFileName(self, "Speicherort", f"export.{ext}",
                                               f"Datei (*.{ext});;Alle Dateien (*)")
        if path: self.le_output.setText(path)

    def _on_format_change(self, text: str):
        ext, _ = FORMATS.get(text, ("mp4",""))
        if self.le_output.text() and "." in self.le_output.text():
            base = os.path.splitext(self.le_output.text())[0]
            self.le_output.setText(f"{base}.{ext}")

    def _on_resolution(self, text: str):
        w, h = RESOLUTION_PRESETS.get(text, (0,0))
        self.sp_res_w.setValue(w); self.sp_res_h.setValue(h)

    def _on_qmode(self, text: str):
        crf_mode = "CRF" in text
        self.sl_crf.setVisible(crf_mode);    self.lbl_crf.setVisible(crf_mode)
        self.sp_bitrate.setVisible(not crf_mode)

    def get_config(self) -> dict:
        fmt_key       = self.cmb_format.currentText()
        ext, vcodec   = FORMATS.get(fmt_key, ("mp4","libx264"))
        acodec_map    = {"AAC":"aac","MP3":"libmp3lame","Opus":"libopus",
                         "FLAC":"flac","PCM (WAV)":"pcm_s16le","Kopieren":"copy"}
        acodec        = acodec_map.get(self.cmb_acodec.currentText(), "aac")
        fps_val       = self.cmb_fps.currentText()
        fps           = None if fps_val == "Original" else int(fps_val)
        crf_mode      = "CRF" in self.cmb_quality_mode.currentText()
        hw            = self._hw if self.cb_hw_enc.isChecked() else None
        ch_map        = {"Stereo (2ch)": 2, "Mono (1ch)": 1, "5.1 (6ch)": 6}
        ar_val        = self.cmb_arate.currentText()
        arate         = None if ar_val == "Original" else int(ar_val)
        return {
            "output_path":  self.le_output.text().strip(),
            "clips":        self.clips,
            "video_codec":  vcodec,
            "audio_codec":  acodec,
            "container":    ext,
            "crf":          self.sl_crf.value() if crf_mode else None,
            "video_bitrate":self.sp_bitrate.value() if not crf_mode else None,
            "audio_bitrate":self.sp_abitrate.value(),
            "preset":       self.cmb_preset.currentText(),
            "fps":          fps,
            "scale_w":      self.sp_res_w.value(),
            "scale_h":      self.sp_res_h.value(),
            "audio_channels": ch_map.get(self.cmb_channels.currentText(), 2),
            "audio_rate":   arate,
            "no_audio":     self.cb_no_audio.isChecked(),
            "fast_start":   self.cb_fast_start.isChecked(),
            "two_pass":     self.cb_two_pass.isChecked(),
            "hw_encoder":   hw,
            "start_time":   self.dsp_start.value() or None,
            "end_time":     self.dsp_end.value()   or None,
            "meta_title":   self.le_meta_title.text(),
            "meta_author":  self.le_meta_author.text(),
        }
