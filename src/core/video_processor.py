from __future__ import annotations

import json
import os
import shutil
import subprocess
from typing import Optional

from core.models import ClipEffects, TransitionType


class VideoProcessor:
    def __init__(self):
        self.ffmpeg  = self._find("ffmpeg")
        self.ffprobe = self._find("ffprobe")

    @staticmethod
    def _find(name: str) -> str:
        found = shutil.which(name)
        if found:
            return found
        local = os.path.join(
            os.path.dirname(__file__), "..", "..", "ffmpeg", f"{name}.exe"
        )
        if os.path.exists(local):
            return os.path.normpath(local)
        return name

    def get_info(self, path: str) -> Optional[dict]:
        try:
            cmd = [self.ffprobe, "-v", "quiet", "-print_format", "json",
                   "-show_format", "-show_streams", path]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            data = json.loads(r.stdout)
        except Exception:
            return None

        fmt  = data.get("format", {})
        secs = float(fmt.get("duration", 0) or 0)
        h, rest = divmod(int(secs), 3600)
        m, s    = divmod(rest, 60)

        info: dict = {
            "duration_seconds": secs,
            "duration": f"{h:02d}:{m:02d}:{s:02d}",
            "format":   fmt.get("format_long_name", "?"),
            "size":     self._fmt_size(int(fmt.get("size", 0) or 0)),
        }
        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video":
                info["width"]  = stream.get("width",  0)
                info["height"] = stream.get("height", 0)
                info["codec"]  = stream.get("codec_name", "?")
                try:
                    n, d = stream.get("r_frame_rate", "0/1").split("/")
                    info["fps"] = f"{int(n)/int(d):.2f}" if int(d) else "?"
                except Exception:
                    info["fps"] = "?"
                break
        return info

    def export(
        self,
        input_path:  str,
        output_path: str,
        *,
        start_time:   Optional[float]      = None,
        end_time:     Optional[float]       = None,
        fmt:          str                   = "mp4",
        quality:      str                   = "medium",
        effects:      Optional[ClipEffects] = None,
        transition:   TransitionType         = TransitionType.NONE,
        fps:          Optional[int]         = None,
        width:        Optional[int]         = None,
        height:       Optional[int]         = None,
        bitrate_kbps: Optional[int]         = None,
    ) -> bool:
        effects = effects or ClipEffects()
        crf = {"high": "18", "medium": "23", "low": "28"}.get(quality, "23")

        cmd: list[str] = [self.ffmpeg, "-y"]
        if start_time is not None:
            cmd += ["-ss", f"{start_time:.4f}"]
        cmd += ["-i", input_path]
        if start_time is not None and end_time is not None and end_time > start_time:
            cmd += ["-t", f"{end_time - start_time:.4f}"]

        vf = self._build_vf(effects, transition, fps, width, height)
        af = self._build_af(effects)
        if vf:
            cmd += ["-vf", vf]
        if af:
            cmd += ["-af", af]
        if fps:
            cmd += ["-r", str(fps)]

        if fmt == "webm":
            cmd += ["-c:v", "libvpx-vp9", "-crf", crf, "-b:v", "0",
                    "-c:a", "libopus"]
        else:
            cmd += ["-c:v", "libx264", "-crf", crf, "-preset", "medium",
                    "-c:a", "aac", "-b:a", "192k"]

        if bitrate_kbps:
            cmd += ["-maxrate", f"{bitrate_kbps}k",
                    "-bufsize", f"{bitrate_kbps * 2}k"]

        cmd.append(output_path)
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=600)
            return r.returncode == 0
        except Exception:
            return False

    @staticmethod
    def _build_vf(fx: ClipEffects, tr: TransitionType,
                  fps: Optional[int], width: Optional[int],
                  height: Optional[int]) -> str:
        parts: list[str] = []

        if (fx.brightness != 0.0 or fx.contrast != 1.0
                or fx.saturation != 1.0 or fx.gamma != 1.0):
            parts.append(
                f"eq=brightness={fx.brightness:.3f}"
                f":contrast={fx.contrast:.3f}"
                f":saturation={fx.saturation:.3f}"
                f":gamma={fx.gamma:.3f}"
            )

        if tr == TransitionType.CROSSFADE:
            parts.append("fade=t=in:st=0:d=0.5,fade=t=out:st=0:d=0.5")
        elif tr == TransitionType.DIP_BLACK:
            parts.append(
                "fade=t=in:st=0:d=0.5:color=black,"
                "fade=t=out:st=0:d=0.5:color=black"
            )
        elif tr == TransitionType.DIP_WHITE:
            parts.append(
                "fade=t=in:st=0:d=0.5:color=white,"
                "fade=t=out:st=0:d=0.5:color=white"
            )

        if fx.speed != 1.0:
            parts.append(f"setpts={1.0/fx.speed:.4f}*PTS")

        if width and height:
            parts.append(f"scale={width}:{height}")
        elif width:
            parts.append(f"scale={width}:-2")
        elif height:
            parts.append(f"scale=-2:{height}")

        return ",".join(parts)

    @staticmethod
    def _build_af(fx: ClipEffects) -> str:
        parts: list[str] = []

        if fx.audio_gain != 1.0:
            parts.append(f"volume={fx.audio_gain:.3f}")

        if fx.speed != 1.0:
            r = fx.speed
            atempo: list[str] = []
            while r > 2.0:
                atempo.append("atempo=2.0")
                r /= 2.0
            while r < 0.5:
                atempo.append("atempo=0.5")
                r /= 0.5
            atempo.append(f"atempo={r:.4f}")
            parts.extend(atempo)

        return ",".join(parts)

    @staticmethod
    def _fmt_size(b: int) -> str:
        size = float(b)
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
