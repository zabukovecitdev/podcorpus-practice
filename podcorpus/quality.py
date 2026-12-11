"""Clip-level quality filters (SPEC §5)."""
from __future__ import annotations

from .audio import clipped_fraction, rms_dbfs
from .config import Config
from .segment import Clip


def reject_reason(clip: Clip, cfg: Config) -> str | None:
    """Return why a clip should be dropped, or None to keep it."""
    if clip.audio.size == 0:
        return "empty_audio"
    if not clip.text.strip():
        return "empty_text"
    duration_ms = clip.end_ms - clip.start_ms
    if duration_ms < cfg.min_clip_ms:
        return "too_short"
    if duration_ms > cfg.max_clip_ms:
        return "too_long"
    if clipped_fraction(clip.audio, cfg.clip_level) > cfg.max_clipped_fraction:
        return "clipped"
    if rms_dbfs(clip.audio) < cfg.min_rms_dbfs:
        return "too_quiet"
    return None
