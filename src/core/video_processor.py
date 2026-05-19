import json
import os
import shutil
import subprocess
import tempfile
from typing import Optional


class VideoProcessor:
    """Wrapper um FFmpeg / FFprobe für alle Videoverarbeitungsoperationen."""

    def __init__(self):
        self.ffmpeg  = self._suche_binary("ffmpeg")
        self.ffprobe = self._suche_binary("ffprobe")

    # ------------------------------------------------------------------ #
    @staticmethod
    def _suche_binary(name: str) -> str:
        # 1) Im System-PATH
        gefunden = shutil.which(name)
        if gefunden:
            return gefunden
        # 2) Im ffmpeg/-Unterordner neben der App
        lokal = os.path.join(
            os.path.dirname(__file__), "..", "..", "ffmpeg", f"{name}.exe"
        )
        if os.path.exists(lokal):
            return os.path.normpath(lokal)
        return name  # Fallback → Fehler tritt erst beim Aufruf auf

    # ------------------------------------------------------------------ #
    def get_video_info(self, path: str) -> Optional[dict]:
        try:
            cmd = [
                self.ffprobe,
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                path,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            data   = json.loads(result.stdout)
        except Exception as exc:
            print(f"[VideoProcessor] ffprobe-Fehler: {exc}")
            return None

        info: dict = {}

        if fmt := data.get("format", {}):
            dauer = float(fmt.get("duration", 0))
            info["duration_seconds"] = dauer
            h, rest = divmod(int(dauer), 3600)
            m, s    = divmod(rest, 60)
            info["duration"] = f"{h:02d}:{m:02d}:{s:02d}"
            info["format"]   = fmt.get("format_long_name", "Unbekannt")
            info["size"]     = self._fmt_groesse(int(fmt.get("size", 0)))

        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video":
                info["width"]  = stream.get("width", 0)
                info["height"] = stream.get("height", 0)
                info["codec"]  = stream.get("codec_name", "?")
                try:
                    num, den   = stream.get("r_frame_rate", "0/1").split("/")
                    info["fps"] = f"{int(num)/int(den):.2f}" if int(den) else "?"
                except Exception:
                    info["fps"] = "?"
                break

        return info

    # ------------------------------------------------------------------ #
    def export_video(
        self,
        input_path:  str,
        output_path: str,
        start_time:  float | None = None,
        end_time:    float | None = None,
        format:      str          = "mp4",
        quality:     str          = "mittel",
    ) -> bool:
        crf_map = {"hoch": "18", "mittel": "23", "niedrig": "28"}
        crf = crf_map.get(quality, "23")

        cmd: list[str] = [self.ffmpeg, "-y"]

        if start_time is not None:
            cmd += ["-ss", f"{start_time:.4f}"]

        cmd += ["-i", input_path]

        if start_time is not None and end_time is not None and end_time > start_time:
            cmd += ["-t", f"{end_time - start_time:.4f}"]

        if format == "webm":
            cmd += ["-c:v", "libvpx-vp9", "-crf", crf, "-b:v", "0",
                    "-c:a", "libopus"]
        else:
            cmd += ["-c:v", "libx264", "-crf", crf, "-preset", "medium",
                    "-c:a", "aac", "-b:a", "192k"]

        cmd.append(output_path)

        try:
            result = subprocess.run(cmd, capture_output=True, timeout=600)
            if result.returncode != 0:
                print("[VideoProcessor] FFmpeg stderr:",
                      result.stderr.decode(errors="replace"))
            return result.returncode == 0
        except Exception as exc:
            print(f"[VideoProcessor] Export-Fehler: {exc}")
            return False

    # ------------------------------------------------------------------ #
    def schneide_und_fasse_zusammen(
        self,
        segmente:    list[tuple[str, float, float]],
        output_path: str,
    ) -> bool:
        """Mehrere (Datei, Start, Ende)-Segmente zu einer Datei zusammenführen."""
        temp_files: list[str] = []

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as list_file:
            list_path = list_file.name
            for i, (pfad, start, ende) in enumerate(segmente):
                tmp = tempfile.mktemp(suffix=f"_seg{i}.mp4")
                if self.export_video(pfad, tmp, start, ende):
                    temp_files.append(tmp)
                    list_file.write(f"file '{tmp}'\n")

        cmd = [
            self.ffmpeg, "-y",
            "-f", "concat", "-safe", "0",
            "-i", list_path,
            "-c", "copy",
            output_path,
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=600)
            return result.returncode == 0
        except Exception as exc:
            print(f"[VideoProcessor] Merge-Fehler: {exc}")
            return False
        finally:
            os.unlink(list_path)
            for f in temp_files:
                if os.path.exists(f):
                    os.unlink(f)

    # ------------------------------------------------------------------ #
    @staticmethod
    def _fmt_groesse(b: int) -> str:
        for einheit in ("B", "KB", "MB", "GB"):
            if b < 1024:
                return f"{b:.1f} {einheit}"
            b //= 1024
        return f"{b:.1f} TB"
