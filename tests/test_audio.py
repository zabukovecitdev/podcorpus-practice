import numpy as np

from podcorpus.audio import clipped_fraction, dominant_hz, pcm_to_float, resample, rms_dbfs


def test_pcm_to_float_range():
    pcm = np.array([-32768, 0, 32767], dtype=np.int16)
    out = pcm_to_float(pcm)
    assert out.dtype == np.float32
    assert out.min() == -1.0 and out.max() < 1.0


def test_resample_length_and_tone():
    sr_in, sr_out = 44_100, 16_000
    t = np.arange(sr_in) / sr_in
    x = np.sin(2 * np.pi * 440 * t).astype(np.float32)
    y = resample(x, sr_in, sr_out)
    assert len(y) == sr_out
    assert abs(dominant_hz(y, sr_out) - 440) < 2


def test_rms_dbfs_of_full_scale_sine():
    t = np.arange(16_000) / 16_000
    assert abs(rms_dbfs(np.sin(2 * np.pi * 100 * t)) - (-3.01)) < 0.05


def test_clipped_fraction():
    x = np.array([0.0, 0.5, 1.0, -1.0])
    assert clipped_fraction(x, 0.999) == 0.5
