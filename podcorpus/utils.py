from __future__ import annotations

import hashlib

import numpy as np


def bucket_of(key: str, buckets: int = 100) -> int:
    """Map a key to a bucket in [0, buckets)."""
    return hash(key) % buckets


def audio_sha1(audio: np.ndarray) -> str:
    return hashlib.sha1(np.ascontiguousarray(audio, dtype=np.float32).tobytes()).hexdigest()
