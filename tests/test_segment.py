import numpy as np

from podcorpus.asr_client import AsrSegment
from podcorpus.segment import cut_clips, ms_to_sample
from podcorpus.source import Episode


def _episode(sr=16_000, seconds=3):
    audio = np.arange(sr * seconds, dtype=np.float32)
    return Episode("ep_1", "show", "t", "en", "owned", sr, audio)


def test_ms_to_sample():
    assert ms_to_sample(1000, 16_000) == 16_000
    assert ms_to_sample(250, 16_000) == 4_000


def test_cut_clips_ids_and_boundaries():
    ep = _episode()
    segs = [AsrSegment(0, 1000, "a", "s1", 0.9), AsrSegment(1500, 2500, "b", "s2", 0.9)]
    clips = cut_clips(ep, ep.audio, ep.sample_rate, segs)
    assert [c.clip_id for c in clips] == ["ep_1_0000", "ep_1_0001"]
    assert clips[1].audio[0] == 24_000  # starts at 1.5 s
    for c, s in zip(clips, segs):
        expected = (s.end_ms - s.start_ms) * 16
        assert len(c.audio) == expected  # SPEC §4: exactly (end_ms - start_ms) * 16
