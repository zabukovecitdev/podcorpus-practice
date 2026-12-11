"""Train/eval split assignment (SPEC §6)."""
from __future__ import annotations

from .config import Config
from .segment import Clip
from .utils import bucket_of


def assign_split(clip: Clip, cfg: Config) -> str:
    # SPEC §6: assignment is per speaker, so no voice appears in both splits.
    return "eval" if bucket_of(clip.speaker_id) < cfg.eval_percent else "train"
