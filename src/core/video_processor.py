import json, os, shutil, subprocess, tempfile
from typing import Optional, Callable


class VideoProcessor:
    def __init__(self):
        self.ffmpeg  = self._find("ffmpeg")
        self.ffprobe = self._find("ffprobe")

    @staticmethod
    def _find(name: str) -> str:
        hit = shutil.which(name)
        if hit:
            return hit
        local = os.path.join(os.path.dirname(__file__), "..", "..", "ffmpeg", f"{name}.exe")
        if os.path.exists(local):
            return os.path.normpath(local)
        return name

    # ─────────── Info ─────────── #

    def get_video_info(self, path: str) -> Optional[dict]:
        try:
            cmd = [self.ffprobe, "-v", "quiet", "-print_format", "json",
                   "-show_format", "-show_streams", path]
            r   = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            data = json.loads(r.stdout)
        except Exception as e:
            print(f"[ffprobe] {e}")
            return None

        info: dict = {}
        if fmt := data.get("format", {}):
            dur = float(fmt.get("duration", 0))
            info["duration_seconds"] = dur
            h, rest = divmod(int(dur), 3600)
            m, s    = divmod(rest, 60)
            info["duration"] = f"{h:02d}:{m:02d}:{s:02d}"
            info["format"]   = fmt.get("format_long_name", "?")
            info["size"]     = self._fmt_size(int(fmt.get("size", 0)))

        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video":
                info["width"]  = stream.get("width", 0)
                info["height"] = stream.get("height", 0)
                info["codec"]  = stream.get("codec_name", "?")
                try:
                    n, d   = stream.get("r_frame_rate","0/1").split("/")
                    info["fps"] = f"{int(n)/int(d):.3f}" if int(d) else "?"
                except Exception:
                    info["fps"] = "?"
                break
        return info

    # ─────────── Filter-Chain-Builder ─────────── #

    def build_video_filters(self, effects: dict) -> Optional[str]:
        f: list[str] = []

        # Bild (eq)
        eq = []
        if b := effects.get("brightness", 0):
            eq.append(f"brightness={b/100:.4f}")
        if c := effects.get("contrast", 0):
            eq.append(f"contrast={1+c/100:.4f}")
        if s := effects.get("saturation", 0):
            eq.append(f"saturation={max(0,1+s/100):.4f}")
        if g := effects.get("gamma", 0):
            eq.append(f"gamma={max(0.1,1+g/100):.4f}")
        if eq:
            f.append("eq=" + ":".join(eq))

        # Belichtung (exposure via lut)
        if exp := effects.get("exposure", 0):
            factor = 2 ** (exp / 50)
            f.append(f"lutrgb=r='min(val*{factor:.4f},255)':g='min(val*{factor:.4f},255)':b='min(val*{factor:.4f},255)'")

        # Hue
        if hue := effects.get("hue", 0):
            f.append(f"hue=h={hue}")

        # Farbe – Highlights/Shadows (curves)
        hl = effects.get("highlights", 0)
        sh = effects.get("shadows",    0)
        bl = effects.get("blacks",     0)
        wh = effects.get("whites",     0)
        if any([hl, sh, bl, wh]):
            p0  = max(0, bl/400)
            p1  = 0.25 + sh/800
            p3  = 0.75 + hl/800
            p4  = min(1, 1 + wh/400)
            f.append(f"curves=all='{p0:.3f}/0 {p1:.3f}/0.25 0.5/0.5 {p3:.3f}/0.75 1/{p4:.3f}'")

        # Farbtemperatur
        if temp := effects.get("temperature", 0):
            rr = 1 + temp/400;  bb = 1 - temp/400
            f.append(f"colorchannelmixer=rr={rr:.4f}:bb={bb:.4f}")

        # Tönung (tint – Grünkanal)
        if tint := effects.get("tint", 0):
            gg = 1 + tint/400
            f.append(f"colorchannelmixer=gg={gg:.4f}")

        # Lebendigkeit (vibrance – vereinfacht als zusätzliche Sättigung)
        if vib := effects.get("vibrance", 0):
            f.append(f"eq=saturation={max(0,1+vib/200):.4f}")

        # Weichzeichner
        if blur := effects.get("blur", 0):
            sigma = blur / 10.0
            f.append(f"gblur=sigma={sigma:.2f}")

        # Schärfen
        if sh2 := effects.get("sharpen", 0):
            amt = sh2 / 50.0
            f.append(f"unsharp=5:5:{amt:.3f}:5:5:0")

        # Rauschreduzierung
        if dn := effects.get("denoise", 0):
            s = dn / 10.0
            f.append(f"hqdn3d={s:.1f}:{s*0.75:.1f}:{s*1.5:.1f}:{s*1.125:.1f}")

        # Vignette
        if vig := effects.get("vignette", 0):
            angle = vig / 100.0 * 1.2
            f.append(f"vignette=PI/{max(0.01,1/angle):.2f}" if angle > 0 else "")

        # Filmkorn
        if grain := effects.get("film_grain", 0):
            strength = int(grain / 100 * 25)
            f.append(f"noise=alls={strength}:allf=t")

        # Schwarzweiß
        if effects.get("grayscale"):
            f.append("hue=s=0")

        # Sepia
        if effects.get("sepia"):
            f.append("colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131")

        # Vintage
        if effects.get("vintage"):
            f.append("curves=preset=vintage")

        # Spiegeln
        if effects.get("flip_h"):
            f.append("hflip")
        if effects.get("flip_v"):
            f.append("vflip")

        # Drehen
        rot_map = {90: "transpose=1", 180: "vflip,hflip", 270: "transpose=2"}
        if rot := rot_map.get(effects.get("rotate", 0)):
            f.append(rot)

        # Freies Drehen
        if fr := effects.get("free_rotate", 0.0):
            if fr != 0:
                f.append(f"rotate={fr}*PI/180:fillcolor=black")

        # Zuschneiden
        cw = effects.get("crop_w", 0); ch = effects.get("crop_h", 0)
        if cw > 0 and ch > 0:
            cx = effects.get("crop_x", 0); cy = effects.get("crop_y", 0)
            f.append(f"crop={cw}:{ch}:{cx}:{cy}")

        # Skalieren
        sw = effects.get("scale_w", 0); sh2 = effects.get("scale_h", 0)
        if sw > 0 and sh2 > 0:
            f.append(f"scale={sw}:{sh2}")

        # Wasserzeichen
        wm = effects.get("watermark_path", "")
        # (wird separat als filter_complex behandelt – hier nur Platzhalter)

        # Text-Overlay
        if text := effects.get("text", ""):
            fsize  = effects.get("text_size", 48)
            fcolor = effects.get("text_color", "white").replace("#","0x")
            tx     = effects.get("text_x", "(w-text_w)/2")
            ty     = effects.get("text_y", "h-text_h-20")
            safe   = text.replace("'", "\\'").replace(":", "\\:")
            f.append(f"drawtext=text='{safe}':fontcolor={fcolor}:fontsize={fsize}:"
                     f"x={tx}:y={ty}:shadowcolor=black:shadowx=2:shadowy=2")

        # Speed (Video)
        speed = effects.get("speed", 1.0)
        if speed != 1.0:
            pts = 1.0 / speed
            f.append(f"setpts={pts:.6f}*PTS")

        # Reverse
        if effects.get("reverse"):
            f.append("reverse")

        return ",".join(v for v in f if v) or None

    def build_audio_filters(self, effects: dict) -> Optional[str]:
        f: list[str] = []

        # Lautstärke
        vol = effects.get("volume", 100)
        if vol != 100:
            f.append(f"volume={vol/100:.4f}")

        # Stummschalten
        if effects.get("mute"):
            f.append("volume=0")

        # Fade In
        if fi := effects.get("fade_in", 0):
            if fi > 0:
                f.append(f"afade=t=in:st=0:d={fi:.2f}")

        # Fade Out  (Dauer unbekannt hier – wird bei Nutzung errechnet)
        if fo := effects.get("fade_out", 0):
            if fo > 0:
                f.append(f"afade=t=out:st=999:d={fo:.2f}")

        # Equalizer
        if bass := effects.get("bass", 0):
            f.append(f"equalizer=f=100:width_type=o:width=2:g={bass}")
        if mid := effects.get("mid", 0):
            f.append(f"equalizer=f=1000:width_type=o:width=2:g={mid}")
        if treble := effects.get("treble", 0):
            f.append(f"equalizer=f=10000:width_type=o:width=2:g={treble}")

        # Normalisieren
        if effects.get("normalize"):
            f.append("loudnorm")

        # Geschwindigkeit (Audio)
        speed = effects.get("speed", 1.0)
        if speed != 1.0:
            # atempo range: 0.5–2.0, für extremere Werte ketten
            s = speed
            while s > 2.0:
                f.append("atempo=2.0"); s /= 2.0
            while s < 0.5:
                f.append("atempo=0.5"); s *= 2.0
            if abs(s - 1.0) > 0.01:
                f.append(f"atempo={s:.6f}")

        return ",".join(f) or None

    # ─────────── Export ─────────── #

    def export_video(
        self,
        output_path:    str,
        clips:          list,
        video_codec:    str = "libx264",
        audio_codec:    str = "aac",
        container:      str = "mp4",
        crf:            Optional[int] = 23,
        video_bitrate:  Optional[int] = None,
        audio_bitrate:  int = 192,
        preset:         str = "medium",
        fps:            Optional[int] = None,
        scale_w:        int = 0,
        scale_h:        int = 0,
        audio_channels: int = 2,
        audio_rate:     Optional[int] = None,
        no_audio:       bool = False,
        fast_start:     bool = True,
        two_pass:       bool = False,
        hw_encoder:     Optional[str] = None,
        start_time:     Optional[float] = None,
        end_time:       Optional[float] = None,
        meta_title:     str = "",
        meta_author:    str = "",
        progress_cb:    Optional[Callable] = None,
    ) -> bool:
        if not clips:
            return False

        audio_only = video_codec in ("libmp3lame","aac","flac","pcm_s16le")

        # Segmente vorbereiten
        temp_segments: list[str] = []
        concat_list   = tempfile.NamedTemporaryFile(mode="w", suffix=".txt",
                                                     delete=False, encoding="utf-8")
        total   = len(clips)

        for i, clip in enumerate(clips):
            if progress_cb:
                progress_cb(int(i / total * 60), f"Verarbeite Clip {i+1}/{total} …")

            vf = self.build_video_filters(clip.effects)
            af = self.build_audio_filters(clip.effects)

            seg  = tempfile.mktemp(suffix=".mp4")
            cmd  = [self.ffmpeg, "-y"]

            ss = clip.source_start
            t  = clip.duration
            if ss > 0:
                cmd += ["-ss", f"{ss:.6f}"]
            cmd += ["-i", clip.file_path]
            if t > 0:
                cmd += ["-t", f"{t:.6f}"]

            if not audio_only and vf:
                cmd += ["-vf", vf]
            if af:
                cmd += ["-af", af]

            if not audio_only:
                cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "fast"]
            cmd += ["-c:a", "aac", "-b:a", "192k", seg]

            r = subprocess.run(cmd, capture_output=True, timeout=600)
            if r.returncode != 0:
                print(f"[Segment {i}] Fehler:", r.stderr.decode(errors="replace")[-500:])
                continue
            temp_segments.append(seg)
            concat_list.write(f"file '{seg}'\n")

        concat_list.close()

        if progress_cb:
            progress_cb(65, "Clips zusammenführen …")

        # Merge
        merged = tempfile.mktemp(suffix=".mp4")
        cmd_merge = [self.ffmpeg, "-y", "-f", "concat", "-safe", "0",
                     "-i", concat_list.name, "-c", "copy", merged]
        subprocess.run(cmd_merge, capture_output=True, timeout=600)

        if progress_cb:
            progress_cb(75, "Endkodierung …")

        # Finale Kodierung
        cmd_final = [self.ffmpeg, "-y", "-i", merged]

        if start_time:
            cmd_final = [self.ffmpeg, "-y", "-ss", f"{start_time}",
                         "-i", merged, "-t", f"{end_time - start_time}"] if end_time else \
                        [self.ffmpeg, "-y", "-ss", f"{start_time}", "-i", merged]

        # Globale Skalierung
        gvf = []
        if scale_w > 0 and scale_h > 0:
            gvf.append(f"scale={scale_w}:{scale_h}")
        if fps:
            gvf.append(f"fps={fps}")
        if gvf and not audio_only:
            cmd_final += ["-vf", ",".join(gvf)]

        # Video-Codec
        if audio_only:
            cmd_final += ["-vn"]
        else:
            enc = video_codec
            if hw_encoder and hw_encoder not in ("Software (CPU)", "Keine"):
                enc = self._hw_codec(video_codec, hw_encoder)
            cmd_final += ["-c:v", enc]
            if enc in ("libx264","libx265"):
                cmd_final += ["-preset", preset]
            if crf is not None:
                cmd_final += ["-crf", str(crf)]
            elif video_bitrate:
                cmd_final += ["-b:v", f"{video_bitrate}k"]

        # Audio-Codec
        if no_audio:
            cmd_final += ["-an"]
        else:
            cmd_final += ["-c:a", audio_codec]
            if audio_codec not in ("copy","flac","pcm_s16le"):
                cmd_final += ["-b:a", f"{audio_bitrate}k"]
            cmd_final += ["-ac", str(audio_channels)]
            if audio_rate:
                cmd_final += ["-ar", str(audio_rate)]

        # Metadaten
        if meta_title:
            cmd_final += ["-metadata", f"title={meta_title}"]
        if meta_author:
            cmd_final += ["-metadata", f"artist={meta_author}"]

        # Fast-Start (MP4)
        if fast_start and container in ("mp4","mov"):
            cmd_final += ["-movflags", "+faststart"]

        cmd_final.append(output_path)

        if two_pass and not audio_only:
            ok = self._two_pass(cmd_final, output_path, progress_cb)
        else:
            if progress_cb:
                progress_cb(80, "Kodiere …")
            r = subprocess.run(cmd_final, capture_output=True, timeout=7200)
            ok = r.returncode == 0
            if not ok:
                print("[Export]", r.stderr.decode(errors="replace")[-800:])

        # Aufräumen
        try:
            os.unlink(concat_list.name)
            os.unlink(merged)
            for s in temp_segments:
                if os.path.exists(s): os.unlink(s)
        except Exception:
            pass

        if progress_cb:
            progress_cb(100, "Fertig!" if ok else "Fehler!")
        return ok

    def _two_pass(self, cmd: list, out: str, progress_cb) -> bool:
        null = "NUL" if os.name == "nt" else "/dev/null"
        pass1 = [x for x in cmd if x != out]
        pass1 += ["-pass", "1", "-an", "-f", "null", null]
        if "-pass" not in pass1:
            pass1.insert(-3, "-pass")
            pass1.insert(-3, "1")
        if progress_cb: progress_cb(82, "2-Pass: Durchlauf 1 …")
        r1 = subprocess.run(pass1, capture_output=True, timeout=7200)
        if r1.returncode != 0: return False

        pass2 = cmd + ["-pass", "2"]
        if progress_cb: progress_cb(91, "2-Pass: Durchlauf 2 …")
        r2 = subprocess.run(pass2, capture_output=True, timeout=7200)
        return r2.returncode == 0

    def _hw_codec(self, base: str, hw: str) -> str:
        if "NVIDIA" in hw:
            return "h264_nvenc" if "264" in base else "hevc_nvenc"
        if "Intel" in hw:
            return "h264_qsv"   if "264" in base else "hevc_qsv"
        if "AMD" in hw:
            return "h264_amf"   if "264" in base else "hevc_amf"
        return base

    # ─────────── Extras ─────────── #

    def extract_audio(self, input_path: str, output_path: str) -> bool:
        cmd = [self.ffmpeg, "-y", "-i", input_path, "-vn",
               "-c:a", "libmp3lame" if output_path.endswith(".mp3") else "copy",
               output_path]
        r = subprocess.run(cmd, capture_output=True, timeout=300)
        return r.returncode == 0

    def detect_hardware(self) -> str:
        try:
            r = subprocess.run([self.ffmpeg, "-encoders"],
                               capture_output=True, text=True, timeout=10)
            out = r.stdout
            if "h264_nvenc"  in out: return "NVIDIA NVENC"
            if "h264_qsv"    in out: return "Intel QSV"
            if "h264_amf"    in out: return "AMD AMF"
        except Exception:
            pass
        return "Software (CPU)"

    def generate_thumbnail(self, path: str, out: str, time: float = 1.0) -> bool:
        cmd = [self.ffmpeg, "-y", "-ss", f"{time}",
               "-i", path, "-vframes", "1", "-q:v", "3", out]
        r = subprocess.run(cmd, capture_output=True, timeout=30)
        return r.returncode == 0

    @staticmethod
    def _fmt_size(b: int) -> str:
        for u in ("B","KB","MB","GB","TB"):
            if b < 1024: return f"{b:.1f} {u}"
            b //= 1024
        return f"{b:.1f} PB"
