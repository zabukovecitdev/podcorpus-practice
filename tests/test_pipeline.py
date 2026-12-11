import json

import numpy as np

from podcorpus.pipeline import build


def test_build_end_to_end(small_source, tmp_path):
    stats = build(small_source, tmp_path, sleep=lambda s: None)
    total = 0
    for split in ("train", "eval"):
        with np.load(tmp_path / f"{split}.npz") as npz:
            audio, offsets = npz["audio"], npz["offsets"]
            assert audio.dtype == np.float32
            assert int(npz["sample_rate"]) == 16_000
        rows = [json.loads(l) for l in (tmp_path / f"{split}.jsonl").read_text().splitlines()]
        assert len(rows) == len(offsets) - 1 == stats["clips"][split]
        assert offsets[-1] == len(audio)
        assert all(r["text"] for r in rows)
        assert audio.size == 0 or np.abs(audio).max() <= 1.0
        total += len(rows)
    assert total > 0
