import numpy as np
import pytest

from podcorpus.config import Config
from podcorpus.quality import reject_reason
from podcorpus.segment import Clip

SR = 16_000


def _clip(ms, amp=0.3, text="hello there"):
    t = np.arange(ms * SR // 1000) / SR
    audio = (amp * np.sin(2 * np.pi * 300 * t)).astype(np.float32)
    return Clip("c", "e", "s", "spk", 0, ms, text, np.clip(audio, -1, 1))


@pytest.mark.parametrize(
    "clip,reason",
    [
        (_clip(3000), None),
        (_clip(50), "too_short"),
        (_clip(600), "too_short"),  # SPEC §5: minimum is 1.0 s
        (_clip(999), "too_short"),
        (_clip(1000), None),
        (_clip(25_000), "too_long"),
        (_clip(3000, amp=1.5), "clipped"),
        (_clip(3000, amp=0.001), "too_quiet"),
        (_clip(3000, text="  "), "empty_text"),
    ],
)
def test_reject_reason(clip, reason):
    assert reject_reason(clip, Config()) == reason
