import numpy as np

from podcorpus.config import Config
from podcorpus.segment import Clip
from podcorpus.split import assign_split


def test_no_speaker_in_both_splits():
    cfg = Config()
    clips = [
        Clip(f"ep_{e}_{i:04d}", f"ep_{e}", "s", f"spk_{i % 5}", 0, 1000, "x", np.zeros(1))
        for e in range(20) for i in range(15)
    ]
    splits_per_speaker = {}
    for c in clips:
        splits_per_speaker.setdefault(c.speaker_id, set()).add(assign_split(c, cfg))
    assert all(len(s) == 1 for s in splits_per_speaker.values()), splits_per_speaker
