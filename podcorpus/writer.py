"""Writes the dataset layout described in SPEC §7."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .segment import Clip
from .utils import audio_sha1


def write_split(out_dir: Path, split: str, clips: list[Clip], sample_rate: int) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    lengths = np.array([len(c.audio) for c in clips], dtype=np.int64)
    offsets = np.zeros(len(clips) + 1, dtype=np.int64)
    np.cumsum(lengths, out=offsets[1:])
    audio = (
        np.concatenate([c.audio.astype(np.float32, copy=False) for c in clips])
        if clips
        else np.zeros(0, dtype=np.float32)
    )
    np.savez(out_dir / f"{split}.npz", audio=audio, offsets=offsets, sample_rate=np.int64(sample_rate))

    with open(out_dir / f"{split}.jsonl", "w", encoding="utf-8") as f:
        for i, c in enumerate(clips):
            row = {
                "index": i,
                "clip_id": c.clip_id,
                "episode_id": c.episode_id,
                "show": c.show,
                "speaker_id": c.speaker_id,
                "start_ms": c.start_ms,
                "end_ms": c.end_ms,
                "duration_ms": c.end_ms - c.start_ms,
                "num_samples": int(lengths[i]),
                "text": c.text,
                "audio_sha1": audio_sha1(c.audio),
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_stats(out_dir: Path, stats: dict) -> None:
    with open(Path(out_dir) / "stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, sort_keys=True)
