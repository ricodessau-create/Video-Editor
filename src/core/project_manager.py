import json, os, uuid
from dataclasses import dataclass, field, asdict


@dataclass
class Clip:
    file_path:      str   = ""
    track_index:    int   = 0
    track_type:     str   = "video"   # "video" | "audio"
    timeline_start: float = 0.0
    timeline_end:   float = 0.0
    source_start:   float = 0.0
    source_end:     float = 0.0
    effects:        dict  = field(default_factory=dict)
    id:             str   = field(default_factory=lambda: uuid.uuid4().hex[:8])

    @property
    def duration(self) -> float:
        return max(0.0, self.timeline_end - self.timeline_start)


class ProjectManager:
    def __init__(self):
        self.file_path: str | None = None
        self._clips: list[Clip]    = []

    def add_clip(self, clip: Clip):
        self._clips.append(clip)

    def save(self, path: str, clips: list[Clip]):
        data = {"version": "2.0", "clips": [asdict(c) for c in clips]}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        self.file_path = path

    def load(self, path: str) -> list[Clip]:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.file_path = path
        clips = []
        for d in data.get("clips", []):
            d.pop("id", None)
            clips.append(Clip(**d))
        return clips
