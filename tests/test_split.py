import numpy as np

from podcorpus.config import Config
from podcorpus.segment import Clip
from podcorpus.split import assign_split


def _clip(i, n_speakers=7):
    return Clip(f"ep_{i // 10}_{i % 10:04d}", f"ep_{i // 10}", "s", f"spk_{i % n_speakers}", 0, 1000, "x", np.zeros(1))


def test_assign_split_is_deterministic():
    cfg = Config()
    clips = [_clip(i) for i in range(200)]
    assert [assign_split(c, cfg) for c in clips] == [assign_split(c, cfg) for c in clips]


def test_eval_fraction_roughly_matches_config():
    # SPEC §6: ~20 % of *speakers* go to eval, so use many speakers.
    cfg = Config()
    splits = [assign_split(_clip(i, n_speakers=5000), cfg) for i in range(5000)]
    assert set(splits) == {"train", "eval"}
    assert abs(splits.count("eval") / len(splits) - cfg.eval_percent / 100) < 0.03
