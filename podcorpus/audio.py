"""Small, dependency-free audio helpers (NumPy only)."""
from __future__ import annotations

import numpy as np


def pcm_to_float(pcm: np.ndarray) -> np.ndarray:
    """Convert 16-bit PCM to float32 in [-1, 1)."""
    if pcm.dtype != np.int16:
        raise TypeError(f"expected int16 PCM, got {pcm.dtype}")
    return pcm.astype(np.float32) / 32768.0


def resample(x: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    """Linear-interpolation resampler. Good enough for this exercise."""
    if src_sr == dst_sr:
        return x.astype(np.float32, copy=False)
    n_out = int(round(len(x) * dst_sr / src_sr))
    t_out = np.arange(n_out, dtype=np.float64) * (src_sr / dst_sr)
    return np.interp(t_out, np.arange(len(x), dtype=np.float64), x).astype(np.float32)


def rms_dbfs(x: np.ndarray) -> float:
    if x.size == 0:
        return float("-inf")
    rms = float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))
    return 20.0 * np.log10(max(rms, 1e-12))


def clipped_fraction(x: np.ndarray, level: float) -> float:
    if x.size == 0:
        return 0.0
    return float(np.mean(np.abs(x) >= level))


def dominant_hz(x: np.ndarray, sr: int) -> float:
    """Frequency of the strongest spectral peak (ignores DC)."""
    if x.size < 2:
        return 0.0
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    freqs = np.fft.rfftfreq(len(x), d=1.0 / sr)
    return float(freqs[int(np.argmax(spec[1:])) + 1])
