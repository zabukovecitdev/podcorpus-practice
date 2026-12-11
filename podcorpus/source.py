"""Reads the episode catalog and audio published by the source."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .audio import pcm_to_float
from .config import Config


@dataclass
class Episode:
    episode_id: str
    show: str
    title: str
    language: str
    license: str
    sample_rate: int
    audio: np.ndarray  # float32 mono in [-1, 1)


def load_catalog(source_dir: Path) -> list[dict]:
    with open(Path(source_dir) / "catalog.json", encoding="utf-8") as f:
        return json.load(f)["episodes"]


def is_eligible(entry: dict, cfg: Config) -> bool:
    lang = entry["language"].lower()
    english = lang == "en" or lang.startswith("en-")
    return english and entry["license"] in cfg.allowed_licenses


def load_episode(source_dir: Path, entry: dict) -> Episode:
    with np.load(Path(source_dir) / entry["audio_path"]) as npz:
        pcm = npz["pcm"]
        sr = int(npz["sample_rate"])
    return Episode(
        episode_id=entry["episode_id"],
        show=entry["show"],
        title=entry["title"],
        language=entry["language"],
        license=entry["license"],
        sample_rate=sr,
        audio=pcm_to_float(pcm),
    )
