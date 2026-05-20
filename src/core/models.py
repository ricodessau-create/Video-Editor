"""
Central data model.
All clip properties live here — nothing is scattered across UI or processor.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional


class TrackType(Enum):
    VIDEO = auto()
    AUDIO = auto()


# ---------------------------------------------------------------------------
# Clip-level effect settings — owned by the Clip, read by VideoProcessor
# ---------------------------------------------------------------------------
@dataclass
class ClipEffects:
    brightness: float = 0.0    # -1.0 … 1.0
    contrast:   float = 1.0    # 0.0 … 3.0
    saturation: float = 1.0    # 0.0 … 3.0
    gamma:      float = 1.0    # 0.1 … 4.0
    speed:      float = 1.0    # 0.1 … 4.0


# ---------------------------------------------------------------------------
# Transition attached to the *start* of a clip
# ---------------------------------------------------------------------------
class TransitionType(Enum):
    NONE       = "none"
    CROSSFADE  = "crossfade"
    DIP_BLACK  = "dip_black"
    DIP_WHITE  = "dip_white"


@dataclass
class Clip:
    id:            int
    source_path:   str
    track_index:   int
    track_type:    TrackType
    start_time_ms: int
    duration_ms:   int
    opacity:       float          = 1.0
    effects:       ClipEffects    = field(default_factory=ClipEffects)
    transition:    TransitionType = TransitionType.NONE
    transition_ms: int            = 500

    def end_time_ms(self) -> int:
        return self.start_time_ms + self.duration_ms

    @property
    def filename(self) -> str:
        return os.path.basename(self.source_path)


import os  # noqa: E402 (after dataclass so filename property works)


@dataclass
class Track:
    index:      int
    name:       str
    track_type: TrackType
    clips:      List[Clip] = field(default_factory=list)


@dataclass
class TimelineModel:
    video_tracks:  List[Track] = field(default_factory=list)
    audio_tracks:  List[Track] = field(default_factory=list)
    next_clip_id:  int         = 1
    duration_ms:   int         = 0

    # ------------------------------------------------------------------
    def _all_tracks(self) -> List[Track]:
        return self.video_tracks + self.audio_tracks

    def ensure_default_tracks(self):
        if not self.video_tracks:
            self._make_track(TrackType.VIDEO, "V1")
        if not self.audio_tracks:
            self._make_track(TrackType.AUDIO, "A1")

    def _make_track(self, kind: TrackType, name: str) -> Track:
        lst = self.video_tracks if kind == TrackType.VIDEO else self.audio_tracks
        t = Track(index=len(lst), name=name, track_type=kind)
        lst.append(t)
        return t

    def add_clip(self, source_path: str, track_type: TrackType,
                 track_index: int, start_time_ms: int, duration_ms: int) -> Clip:
        self.ensure_default_tracks()
        lst = self.video_tracks if track_type == TrackType.VIDEO else self.audio_tracks
        while track_index >= len(lst):
            prefix = "V" if track_type == TrackType.VIDEO else "A"
            self._make_track(track_type, f"{prefix}{len(lst) + 1}")
        clip = Clip(
            id=self.next_clip_id,
            source_path=source_path,
            track_index=track_index,
            track_type=track_type,
            start_time_ms=start_time_ms,
            duration_ms=duration_ms,
        )
        self.next_clip_id += 1
        lst[track_index].clips.append(clip)
        self._recalc_duration()
        return clip

    def find_clip(self, clip_id: int) -> Optional[Clip]:
        for t in self._all_tracks():
            for c in t.clips:
                if c.id == clip_id:
                    return c
        return None

    def reset(self):
        self.video_tracks.clear()
        self.audio_tracks.clear()
        self.next_clip_id = 1
        self.duration_ms = 0

    def _recalc_duration(self):
        self.duration_ms = max(
            (c.end_time_ms() for t in self._all_tracks() for c in t.clips),
            default=0,
        )
