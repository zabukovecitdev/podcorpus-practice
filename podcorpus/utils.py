from __future__ import annotations

import hashlib

import numpy as np


def bucket_of(key: str, buckets: int = 100) -> int:
    """Map a key to a bucket in [0, buckets), stable across runs (SPEC §6).

    Built-in hash() is salted per process (PYTHONHASHSEED), so it must not be used.
    """
    return int(hashlib.sha1(key.encode("utf-8")).hexdigest()[:8], 16) % buckets


def audio_sha1(audio: np.ndarray) -> str:
    return hashlib.sha1(np.ascontiguousarray(audio, dtype=np.float32).tobytes()).hexdigest()
