"""Pipeline configuration. Values must match docs/SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # Output audio format (SPEC §3)
    target_sr: int = 16_000

    # Source eligibility (SPEC §2)
    allowed_licenses: tuple[str, ...] = ("owned", "licensed")

    # Quality filters (SPEC §5)
    min_clip_ms: int = 100          # 1 s
    max_clip_ms: int = 20_000       # 20 s
    clip_level: float = 0.999
    max_clipped_fraction: float = 0.001
    min_rms_dbfs: float = -40.0

    # Splits (SPEC §6)
    eval_percent: int = 20

    # Vendor ASR client (docs/ASR_API.md)
    asr_max_retries: int = 5
