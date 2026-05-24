from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QTabWidget, QLabel, QSlider, QCheckBox, QPushButton,
    QGroupBox, QComboBox, QLineEdit, QColorDialog,
    QFileDialog, QSpinBox, QDoubleSpinBox, QFormLayout,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QColor

DEFAULT_EFFECTS: dict = {
    # Bild
    "brightness": 0, "contrast": 0, "saturation": 0,
    "hue": 0, "gamma": 0, "exposure": 0,
    # Farbe
    "highlights": 0, "shadows": 0, "blacks": 0, "whites": 0,
    "temperature": 0, "tint": 0, "vibrance": 0,
    # Filter
    "blur": 0, "sharpen": 0, "denoise": 0,
    "vignette": 0, "film_grain": 0,
    "grayscale": False, "vintage": False, "sepia": False,
    # Transform
    "flip_h": False, "flip_v": False,
    "rotate": 0, "free_rotate": 0.0,
    "crop_x": 0, "crop_y": 0, "crop_w": 0, "crop_h": 0,
    "scale_w": 0, "scale_h": 0,
    # Geschwindigkeit
    "speed": 1.0, "reverse": False,
    # Audio
    "volume": 100, "fade_in": 0.0, "fade_out": 0.0,
    "bass": 0, "mid": 0, "treble": 0,
    "normalize": False, "mute": False,
    # Text
    "text": "", "text_font": "Arial", "text_size": 48,
    "text_color": "#ffffff", "text_bg": False,
    "text_bg_color": "#000000",
    "text_x": "center", "text_y": "bottom",
    "text_start": 0.0, "text_end": 0.0,
    # Wasserzeichen
    "watermark_path": "", "watermark_pos": "unten-rechts",
    "watermark_opacity": 80, "watermark_scale": 20,
    # Sonstiges
    "stabilize": False,
}


def _make_slider(parent, lo, hi, default, label: str, unit: str = "") -> tuple:
    """Gibt (row_widget, slider, value_label) zurück."""
    row = QWidget()
    h   = QHBoxLayout(row)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(6)
    lbl_name = QLabel(label)
    lbl_name.setFixedWidth(110)
    slider   = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(lo, hi)
    slider.setValue(default)
    lbl_val  = QLabel(f"{default}{unit}")
    lbl_val.setFixedWidth(44)
    lbl_val.setStyleSheet("color:#aaa;font-size:10px")
    slider.valueChanged.connect(lambda v: lbl_val.setText(f"{v}{unit}"))
    btn_rst  = QPushButton("↺")
    btn_rst.setFixedSize(22, 22)
    btn_rst.setToolTip("Zurücksetzen")
    btn_rst.clicked.connect(lambda: slider.setValue(default))
    h.addWidget(lbl_name)
    h.addWidget(slider)
    h.addWidget(lbl_val)
    h.addWidget(btn_rst)
    return row, slider, lbl_val


class EffectsPanel(QWidget):
    effects_changed = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._effects = DEFAULT_EFFECTS.copy()
        self._changing = False
        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._timer.setInterval(120)
        self._timer.timeout.connect(self._emit)
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(4)

        # Header
        hdr = QHBoxLayout()
        lbl = QLabel("Effekte & Korrekturen")
        lbl.setStyleSheet("font-weight:bold;font-size:13px;padding:2px")
        hdr.addWidget(lbl)
        btn_reset = QPushButton("Alle zurücksetzen")
        btn_reset.setFixedHeight(26)
        btn_reset.clicked.connect(self.reset_all)
        hdr.addWidget(btn_reset)
        root.addLayout(hdr)

        tabs = QTabWidget()
        tabs.addTab(self._tab_bild(),          "🔆 Bild")
        tabs.addTab(self._tab_farbe(),         "🎨 Farbe")
        tabs.addTab(self._tab_filter(),        "🔭 Filter")
        tabs.addTab(self._tab_transform(),     "🔄 Transform")
        tabs.addTab(self._tab_geschwindigkeit(),"⚡ Speed")
        tabs.addTab(self._tab_audio(),         "🔊 Audio")
        tabs.addTab(self._tab_text(),          "💬 Text")
        tabs.addTab(self._tab_watermark(),     "💧 Wasserzeichen")
        root.addWidget(tabs)

    def _scrolled(self, inner: QWidget) -> QScrollArea:
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setWidget(inner)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        return sa

    # ─────────── TAB BILD ─────────── #
    def _tab_bild(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setSpacing(6)
        params = [
            ("brightness",  -100, 100, 0,  "Helligkeit",   ""),
            ("contrast",    -100, 100, 0,  "Kontrast",     ""),
            ("saturation",  -100, 100, 0,  "Sättigung",    ""),
            ("hue",         -180, 180, 0,  "Farbton",      "°"),
            ("gamma",       -100, 100, 0,  "Gamma",        ""),
            ("exposure",    -100, 100, 0,  "Belichtung",   ""),
        ]
        for key, lo, hi, default, label, unit in params:
            row, slider, _ = _make_slider(w, lo, hi, default, label, unit)
            slider.valueChanged.connect(lambda val, k=key: self._set(k, val))
            setattr(self, f"sl_{key}", slider)
            v.addWidget(row)
        v.addStretch()
        return self._scrolled(w)

    # ─────────── TAB FARBE ─────────── #
    def _tab_farbe(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setSpacing(6)
        params = [
            ("highlights",  -100, 100, 0, "Lichter",       ""),
            ("shadows",     -100, 100, 0, "Schatten",      ""),
            ("blacks",      -100, 100, 0, "Tiefen",        ""),
            ("whites",      -100, 100, 0, "Glanzlichter",  ""),
            ("temperature", -100, 100, 0, "Temperatur",    ""),
            ("tint",        -100, 100, 0, "Tönung",        ""),
            ("vibrance",    -100, 100, 0, "Lebendigkeit",  ""),
        ]
        for key, lo, hi, default, label, unit in params:
            row, slider, _ = _make_slider(w, lo, hi, default, label, unit)
            slider.valueChanged.connect(lambda val, k=key: self._set(k, val))
            setattr(self, f"sl_{key}", slider)
            v.addWidget(row)
        v.addStretch()
        return self._scrolled(w)

    # ─────────── TAB FILTER ─────────── #
    def _tab_filter(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setSpacing(6)
        for key, lo, hi, default, label, unit in [
            ("blur",       0, 100, 0, "Weichzeichner",   ""),
            ("sharpen",    0, 100, 0, "Schärfen",        ""),
            ("denoise",    0, 100, 0, "Rauschreduzierung",""),
            ("vignette",   0, 100, 0, "Vignette",        "%"),
            ("film_grain", 0, 100, 0, "Filmkorn",        ""),
        ]:
            row, slider, _ = _make_slider(w, lo, hi, default, label, unit)
            slider.valueChanged.connect(lambda val, k=key: self._set(k, val))
            setattr(self, f"sl_{key}", slider)
            v.addWidget(row)

        for key, label in [("grayscale","Schwarzweiß"),
                            ("vintage",  "Vintage-Look"),
                            ("sepia",    "Sepia"),
                            ("flip_h",   "Horizontal spiegeln"),
                            ("flip_v",   "Vertikal spiegeln")]:
            cb = QCheckBox(label)
            cb.toggled.connect(lambda val, k=key: self._set(k, val))
            setattr(self, f"cb_{key}", cb)
            v.addWidget(cb)
        v.addStretch()
        return self._scrolled(w)

    # ─────────── TAB TRANSFORM ─────────── #
    def _tab_transform(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setSpacing(8)

        grp_rot = QGroupBox("Drehen")
        h_rot   = QHBoxLayout(grp_rot)
        self.cmb_rotate = QComboBox()
        self.cmb_rotate.addItems(["0°", "90° ↻", "180°", "270° ↺"])
        self.cmb_rotate.currentIndexChanged.connect(
            lambda i: self._set("rotate", [0, 90, 180, 270][i]))
        h_rot.addWidget(QLabel("Winkel:"))
        h_rot.addWidget(self.cmb_rotate)

        row_fr, self.sl_free_rotate, _ = _make_slider(w, -45, 45, 0, "Frei (°)", "°")
        self.sl_free_rotate.valueChanged.connect(lambda v: self._set("free_rotate", float(v)))
        h_rot.addWidget(row_fr)
        v.addWidget(grp_rot)

        grp_crop = QGroupBox("Zuschneiden (Pixel)")
        form = QFormLayout(grp_crop)
        for key, label in [("crop_x","X"),("crop_y","Y"),("crop_w","Breite"),("crop_h","Höhe")]:
            sp = QSpinBox()
            sp.setRange(0, 9999)
            sp.valueChanged.connect(lambda val, k=key: self._set(k, val))
            setattr(self, f"sp_{key}", sp)
            form.addRow(label + ":", sp)
        v.addWidget(grp_crop)

        grp_scale = QGroupBox("Skalieren")
        h_sc = QHBoxLayout(grp_scale)
        self.cmb_resolution = QComboBox()
        self.cmb_resolution.addItems(["Original","3840×2160 (4K)","2560×1440 (QHD)",
                                       "1920×1080 (FHD)","1280×720 (HD)","854×480",
                                       "640×360","Benutzerdefiniert"])
        self.cmb_resolution.currentTextChanged.connect(self._on_resolution)
        h_sc.addWidget(self.cmb_resolution)
        self.sp_scale_w = QSpinBox(); self.sp_scale_w.setRange(0,9999); self.sp_scale_w.setPrefix("B:")
        self.sp_scale_h = QSpinBox(); self.sp_scale_h.setRange(0,9999); self.sp_scale_h.setPrefix("H:")
        self.sp_scale_w.valueChanged.connect(lambda v: self._set("scale_w", v))
        self.sp_scale_h.valueChanged.connect(lambda v: self._set("scale_h", v))
        h_sc.addWidget(self.sp_scale_w)
        h_sc.addWidget(self.sp_scale_h)
        v.addWidget(grp_scale)

        v.addStretch()
        return self._scrolled(w)

    def _on_resolution(self, text: str):
        presets = {
            "3840×2160 (4K)": (3840,2160), "2560×1440 (QHD)": (2560,1440),
            "1920×1080 (FHD)": (1920,1080), "1280×720 (HD)": (1280,720),
            "854×480": (854,480), "640×360": (640,360),
        }
        if text in presets:
            w, h = presets[text]
            self.sp_scale_w.setValue(w); self.sp_scale_h.setValue(h)
            self._set("scale_w", w); self._set("scale_h", h)
        elif text == "Original":
            self.sp_scale_w.setValue(0); self.sp_scale_h.setValue(0)
            self._set("scale_w", 0); self._set("scale_h", 0)

    # ─────────── TAB GESCHWINDIGKEIT ─────────── #
    def _tab_geschwindigkeit(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setSpacing(10)
        row_sp, self.sl_speed, self.lbl_speed = _make_slider(w, 10, 400, 100, "Geschwindigkeit","")
        self.sl_speed.valueChanged.connect(lambda val: (
            self.lbl_speed.setText(f"{val/100:.2f}×"),
            self._set("speed", val / 100.0)))
        v.addWidget(row_sp)

        presets_box = QGroupBox("Schnellwahl")
        h_pre = QHBoxLayout(presets_box)
        for lbl, val in [("0.25×",25),("0.5×",50),("1×",100),("1.5×",150),("2×",200),("4×",400)]:
            b = QPushButton(lbl); b.setFixedHeight(26)
            b.clicked.connect(lambda _, v2=val: self.sl_speed.setValue(v2))
            h_pre.addWidget(b)
        v.addWidget(presets_box)

        self.cb_reverse = QCheckBox("Rückwärtswiedergabe")
        self.cb_reverse.toggled.connect(lambda val: self._set("reverse", val))
        v.addWidget(self.cb_reverse)

        v.addStretch()
        return w

    # ─────────── TAB AUDIO ─────────── #
    def _tab_audio(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setSpacing(6)

        row_vol, self.sl_volume, self.lbl_vol = _make_slider(w, 0, 200, 100, "Lautstärke", "%")
        self.sl_volume.valueChanged.connect(lambda val: self._set("volume", val))
        v.addWidget(row_vol)

        grp_fade = QGroupBox("Überblendung")
        form_f   = QFormLayout(grp_fade)
        self.dsp_fade_in  = QDoubleSpinBox(); self.dsp_fade_in.setRange(0,30); self.dsp_fade_in.setSuffix(" s")
        self.dsp_fade_out = QDoubleSpinBox(); self.dsp_fade_out.setRange(0,30); self.dsp_fade_out.setSuffix(" s")
        self.dsp_fade_in.valueChanged.connect( lambda v: self._set("fade_in",  v))
        self.dsp_fade_out.valueChanged.connect(lambda v: self._set("fade_out", v))
        form_f.addRow("Einblenden:", self.dsp_fade_in)
        form_f.addRow("Ausblenden:", self.dsp_fade_out)
        v.addWidget(grp_fade)

        grp_eq = QGroupBox("Equalizer")
        for key, lo, hi, default, label, unit in [
            ("bass",   -20, 20, 0, "Bass",   " dB"),
            ("mid",    -20, 20, 0, "Mitten", " dB"),
            ("treble", -20, 20, 0, "Höhen",  " dB"),
        ]:
            row, sl, _ = _make_slider(grp_eq, lo, hi, default, label, unit)
            sl.valueChanged.connect(lambda val, k=key: self._set(k, val))
            setattr(self, f"sl_{key}", sl)
            grp_eq.layout() or grp_eq.setLayout(QVBoxLayout())
            grp_eq.layout().addWidget(row)
        v.addWidget(grp_eq)

        for key, label in [("normalize","Audio normalisieren"),("mute","Stummschalten")]:
            cb = QCheckBox(label)
            cb.toggled.connect(lambda val, k=key: self._set(k, val))
            setattr(self, f"cb_{key}", cb)
            v.addWidget(cb)

        v.addStretch()
        return self._scrolled(w)

    # ─────────── TAB TEXT ─────────── #
    def _tab_text(self) -> QWidget:
        w = QWidget(); form = QFormLayout(w); form.setSpacing(8)

        self.le_text = QLineEdit()
        self.le_text.setPlaceholderText("Text eingeben …")
        self.le_text.textChanged.connect(lambda t: self._set("text", t))
        form.addRow("Text:", self.le_text)

        self.le_font = QLineEdit("Arial")
        self.le_font.textChanged.connect(lambda t: self._set("text_font", t))
        form.addRow("Schriftart:", self.le_font)

        self.sp_text_size = QSpinBox(); self.sp_text_size.setRange(8,200); self.sp_text_size.setValue(48)
        self.sp_text_size.valueChanged.connect(lambda v: self._set("text_size", v))
        form.addRow("Schriftgröße:", self.sp_text_size)

        self._text_color = "#ffffff"
        btn_tc = QPushButton("Farbe wählen")
        btn_tc.setStyleSheet("background:#ffffff;color:#000")
        btn_tc.clicked.connect(lambda: self._pick_color("text_color", btn_tc))
        form.addRow("Textfarbe:", btn_tc)
        self.btn_text_color = btn_tc

        self.cb_text_bg = QCheckBox("Hintergrund")
        self.cb_text_bg.toggled.connect(lambda v: self._set("text_bg", v))
        form.addRow("", self.cb_text_bg)

        self.cmb_text_pos = QComboBox()
        self.cmb_text_pos.addItems(["Mitte", "Oben-Links", "Oben-Mitte",
                                    "Unten-Links", "Unten-Mitte", "Unten-Rechts"])
        self.cmb_text_pos.currentTextChanged.connect(self._on_text_pos)
        form.addRow("Position:", self.cmb_text_pos)

        for key, label in [("text_start","Startzeit (s)"),("text_end","Endzeit (s)")]:
            sp = QDoubleSpinBox(); sp.setRange(0,9999); sp.setSuffix(" s")
            sp.valueChanged.connect(lambda v, k=key: self._set(k, v))
            setattr(self, f"dsp_{key}", sp)
            form.addRow(label+":", sp)

        return w

    def _on_text_pos(self, text: str):
        pos_map = {
            "Mitte":        ("(w-text_w)/2", "(h-text_h)/2"),
            "Oben-Links":   ("20",           "20"),
            "Oben-Mitte":   ("(w-text_w)/2", "20"),
            "Unten-Links":  ("20",           "h-text_h-20"),
            "Unten-Mitte":  ("(w-text_w)/2", "h-text_h-20"),
            "Unten-Rechts": ("w-text_w-20",  "h-text_h-20"),
        }
        x, y = pos_map.get(text, ("center","bottom"))
        self._set("text_x", x); self._set("text_y", y)

    # ─────────── TAB WASSERZEICHEN ─────────── #
    def _tab_watermark(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setSpacing(8)

        h_path = QHBoxLayout()
        self.le_wm_path = QLineEdit(); self.le_wm_path.setPlaceholderText("Bilddatei wählen …")
        self.le_wm_path.textChanged.connect(lambda t: self._set("watermark_path", t))
        btn_wm = QPushButton("…"); btn_wm.setFixedWidth(30)
        btn_wm.clicked.connect(self._browse_watermark)
        h_path.addWidget(self.le_wm_path); h_path.addWidget(btn_wm)
        v.addLayout(h_path)

        self.cmb_wm_pos = QComboBox()
        self.cmb_wm_pos.addItems(["Oben-Links","Oben-Rechts","Unten-Links","Unten-Rechts","Mitte"])
        self.cmb_wm_pos.currentTextChanged.connect(lambda t: self._set("watermark_pos", t))
        v.addWidget(QLabel("Position:")); v.addWidget(self.cmb_wm_pos)

        row_op, self.sl_wm_opacity, _ = _make_slider(w, 0, 100, 80, "Transparenz", "%")
        self.sl_wm_opacity.valueChanged.connect(lambda v2: self._set("watermark_opacity", v2))
        v.addWidget(row_op)

        row_sc, self.sl_wm_scale, _ = _make_slider(w, 5, 80, 20, "Größe", "%")
        self.sl_wm_scale.valueChanged.connect(lambda v2: self._set("watermark_scale", v2))
        v.addWidget(row_sc)

        v.addStretch()
        return w

    def _browse_watermark(self):
        p, _ = QFileDialog.getOpenFileName(self,"Wasserzeichen wählen","",
                                           "Bilder (*.png *.jpg *.jpeg *.svg)")
        if p: self.le_wm_path.setText(p)

    # ─────────── Hilfsmethoden ─────────── #

    def _pick_color(self, key: str, btn: QPushButton):
        c = QColorDialog.getColor(QColor(self._effects.get(key,"#ffffff")), self)
        if c.isValid():
            hex_c = c.name()
            self._set(key, hex_c)
            btn.setStyleSheet(f"background:{hex_c};color:{'#000' if c.lightness()>128 else '#fff'}")

    def _set(self, key: str, val):
        if self._changing:
            return
        self._effects[key] = val
        self._timer.start()

    def _emit(self):
        self.effects_changed.emit(self._effects.copy())

    def load_effects(self, effects: dict):
        self._changing = True
        self._effects  = {**DEFAULT_EFFECTS, **effects}
        # Bild
        for key in ["brightness","contrast","saturation","hue","gamma","exposure"]:
            sl = getattr(self, f"sl_{key}", None)
            if sl: sl.setValue(int(self._effects.get(key, 0)))
        # Farbe
        for key in ["highlights","shadows","blacks","whites","temperature","tint","vibrance"]:
            sl = getattr(self, f"sl_{key}", None)
            if sl: sl.setValue(int(self._effects.get(key, 0)))
        # Filter
        for key in ["blur","sharpen","denoise","vignette","film_grain"]:
            sl = getattr(self, f"sl_{key}", None)
            if sl: sl.setValue(int(self._effects.get(key, 0)))
        for key in ["grayscale","vintage","sepia","flip_h","flip_v"]:
            cb = getattr(self, f"cb_{key}", None)
            if cb: cb.setChecked(bool(self._effects.get(key, False)))
        # Speed
        self.sl_speed.setValue(int(self._effects.get("speed", 1.0) * 100))
        self.cb_reverse.setChecked(bool(self._effects.get("reverse", False)))
        # Audio
        self.sl_volume.setValue(int(self._effects.get("volume", 100)))
        self.dsp_fade_in.setValue(float(self._effects.get("fade_in", 0)))
        self.dsp_fade_out.setValue(float(self._effects.get("fade_out", 0)))
        for key in ["normalize","mute"]:
            cb = getattr(self, f"cb_{key}", None)
            if cb: cb.setChecked(bool(self._effects.get(key, False)))
        # Text
        self.le_text.setText(str(self._effects.get("text","")))
        self.sp_text_size.setValue(int(self._effects.get("text_size", 48)))
        self._changing = False

    def reset_all(self):
        self.load_effects(DEFAULT_EFFECTS.copy())
        self._effects = DEFAULT_EFFECTS.copy()
        self._emit()
