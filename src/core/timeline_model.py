from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional


class TrackType(Enum):
    VIDEO = auto()
    AUDIO = auto()


@dataclass
class Clip:
    id: int
    source_path: str
    track_index: int
    track_type: TrackType
    start_time_ms: int
    duration_ms: int
    in_point_ms: int = 0
    out_point_ms: Optional[int] = None
    opacity: float = 1.0
    speed: float = 1.0

    def end_time_ms(self) -> int:
        return self.start_time_ms + self.duration_ms


@dataclass
class Track:
    index: int
    name: str
    track_type: TrackType
    clips: List[Clip] = field(default_factory=list)


@dataclass
class TimelineModel:
    video_tracks: List[Track] = field(default_factory=list)
    audio_tracks: List[Track] = field(default_factory=list)
    next_clip_id: int = 1
    duration_ms: int = 0

    def add_track(self, track_type: TrackType, name: str) -> Track:
        if track_type == TrackType.VIDEO:
            index = len(self.video_tracks)
            track = Track(index=index, name=name, track_type=track_type)
            self.video_tracks.append(track)
        else:
            index = len(self.audio_tracks)
            track = Track(index=index, name=name, track_type=track_type)
            self.audio_tracks.append(track)
        return track

    def ensure_default_tracks(self):
        if not self.video_tracks:
            self.add_track(TrackType.VIDEO, "V1")
        if not self.audio_tracks:
            self.add_track(TrackType.AUDIO, "A1")

    def add_clip(
        self,
        source_path: str,
        track_type: TrackType,
        track_index: int,
        start_time_ms: int,
        duration_ms: int,
    ) -> Clip:
        self.ensure_default_tracks()
        if track_type == TrackType.VIDEO:
            track_list = self.video_tracks
        else:
            track_list = self.audio_tracks
        if track_index >= len(track_list):
            for _ in range(len(track_list), track_index + 1):
                name_prefix = "V" if track_type == TrackType.VIDEO else "A"
                self.add_track(track_type, f"{name_prefix}{len(track_list) + 1}")
        track = track_list[track_index]
        clip = Clip(
            id=self.next_clip_id,
            source_path=source_path,
            track_index=track.index,
            track_type=track_type,
            start_time_ms=start_time_ms,
            duration_ms=duration_ms,
        )
        self.next_clip_id += 1
        track.clips.append(clip)
        self._recalc_duration()
        return clip

    def get_all_tracks(self) -> List[Track]:
        return self.video_tracks + self.audio_tracks

    def find_clip_by_id(self, clip_id: int) -> Optional[Clip]:
        for track in self.get_all_tracks():
            for clip in track.clips:
                if clip.id == clip_id:
                    return clip
        return None

    def _recalc_duration(self):
        max_end = 0
        for track in self.get_all_tracks():
            for clip in track.clips:
                max_end = max(max_end, clip.end_time_ms())
        self.duration_ms = max_end
