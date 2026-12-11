import json

import numpy as np

from podcorpus.audio import dominant_hz
from podcorpus.fixture import ShowSpec, make_fixture
from podcorpus.pipeline import build

SHOWS = (ShowSpec("hifi", 44_100, ("spk_h1", "spk_h2"), (("hf_001", "en", "owned"),)),)


def test_44k_show_clips_match_their_transcripts(tmp_path):
    source = make_fixture(tmp_path / "src", shows=SHOWS, seed=3, n_utts=8)
    out = tmp_path / "out"
    build(source, out, sleep=lambda s: None)

    truth = {(u["start_ms"], u["end_ms"]): u["tone_hz"]
             for u in json.loads((source / "ground_truth" / "hf_001.json").read_text())["utterances"]}
    checked = 0
    for split in ("train", "eval"):
        with np.load(out / f"{split}.npz") as z:
            audio, offsets = z["audio"], z["offsets"]
        for line in (out / f"{split}.jsonl").read_text().splitlines():
            r = json.loads(line)
            clip = audio[offsets[r["index"]]:offsets[r["index"] + 1]]
            assert abs(len(clip) - r["duration_ms"] * 16) <= 1
            assert abs(dominant_hz(clip, 16_000) - truth[(r["start_ms"], r["end_ms"])]) <= 5
            checked += 1
    # 8 utterances, of which clipped/quiet/short (4) are filtered by design
    assert checked >= 4
