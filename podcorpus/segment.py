"""Cuts episode audio into clips using ASR segment timestamps."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .asr_client import AsrSegment
from .source import Episode


@dataclass
class Clip:
    clip_id: str
    episode_id: str
    show: str
    speaker_id: str
    start_ms: int
    end_ms: int
    text: str
    audio: np.ndarray


def ms_to_sample(ms: int, sample_rate: int) -> int:
    return (ms * sample_rate) // 1000


def cut_clips(episode: Episode, audio: np.ndarray, sample_rate: int, segments: list[AsrSegment]) -> list[Clip]:
    clips = []
    for i, seg in enumerate(segments):
        start = ms_to_sample(seg.start_ms, sample_rate)
        # ASR intervals are half-open [start_ms, end_ms) (ASR_API.md, SPEC §4).
        end = ms_to_sample(seg.end_ms, sample_rate)
        clips.append(
            Clip(
                clip_id=f"{episode.episode_id}_{i:04d}",
                episode_id=episode.episode_id,
                show=episode.show,
                speaker_id=seg.speaker,
                start_ms=seg.start_ms,
                end_ms=seg.end_ms,
                text=seg.text,
                audio=audio[start:end],
            )
        )
    return clips
