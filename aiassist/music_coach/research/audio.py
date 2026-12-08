"""Contracts for offline audio experiments, independent of the web and CV code."""

from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class AudioClip:
    sample_rate_hz: int
    mono_pcm: tuple[float, ...]
    source: Literal["synthetic", "reviewed_recording"]


@dataclass(frozen=True)
class PitchFrame:
    time_seconds: float
    frequency_hz: float | None


@dataclass(frozen=True)
class ChromaFrame:
    time_seconds: float
    pitch_classes_c_to_b: tuple[float, ...]


@dataclass(frozen=True)
class ChordSpan:
    start_seconds: float
    end_seconds: float
    label: str | None


@dataclass(frozen=True)
class AudioAnalysis:
    schema_version: Literal[1]
    algorithm_version: str
    pitch: tuple[PitchFrame, ...]
    chroma: tuple[ChromaFrame, ...]
    chords: tuple[ChordSpan, ...]
    onset_seconds: tuple[float, ...]
    source: Literal["synthetic", "reviewed_recording"]


class AudioEngine(Protocol):
    def analyze(self, clip: AudioClip) -> AudioAnalysis:
        """Implement offline using stages specified in AUDIO_BASELINE_DESIGN.md."""
        ...
