"""Look at what the pipeline produced.

    python -m podcorpus.inspect_dataset summary   --out out
    python -m podcorpus.inspect_dataset clips     --out out --split train [--show S] [--limit N]
    python -m podcorpus.inspect_dataset alignment --out out --source data/source

`alignment` uses the synthetic fixture's ground truth (see docs/FIXTURE.md) to
check that each clip's audio is the utterance its transcript says it is.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from .audio import dominant_hz


def load_split(out_dir: Path, split: str):
    with np.load(Path(out_dir) / f"{split}.npz") as npz:
        audio, offsets, sr = npz["audio"], npz["offsets"], int(npz["sample_rate"])
    with open(Path(out_dir) / f"{split}.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    return audio, offsets, sr, rows


def clip_audio(audio, offsets, i):
    return audio[offsets[i] : offsets[i + 1]]


def cmd_summary(args):
    for split in ("train", "eval"):
        audio, offsets, sr, rows = load_split(args.out, split)
        hours = len(audio) / sr / 3600
        print(f"== {split}: {len(rows)} clips, {hours:.3f} h, {len({r['speaker_id'] for r in rows})} speakers")
        per_show = Counter(r["show"] for r in rows)
        for show, n in sorted(per_show.items()):
            print(f"   {show:<16} {n:>5} clips")
    stats = json.loads((Path(args.out) / "stats.json").read_text())
    print("== skipped episodes:", ", ".join(stats["skipped_episodes"]) or "-")
    print("== rejects by show:")
    for show, reasons in sorted(stats["rejects"].items()):
        print(f"   {show:<16} " + ", ".join(f"{k}={v}" for k, v in sorted(reasons.items())))


def cmd_clips(args):
    audio, offsets, sr, rows = load_split(args.out, args.split)
    shown = 0
    print(f"{'clip_id':<20} {'speaker':<8} {'dur_ms':>7} {'samples':>8} {'peak_hz':>8}  text")
    for r in rows:
        if args.show and r["show"] != args.show:
            continue
        a = clip_audio(audio, offsets, r["index"])
        print(f"{r['clip_id']:<20} {r['speaker_id']:<8} {r['duration_ms']:>7} {r['num_samples']:>8} "
              f"{dominant_hz(a, sr):>8.1f}  {r['text'][:60]}")
        shown += 1
        if shown >= args.limit:
            break


def cmd_alignment(args):
    truth = {}
    for p in (Path(args.source) / "ground_truth").glob("*.json"):
        gt = json.loads(p.read_text())
        for u in gt["utterances"]:
            truth[(gt["episode_id"], u["start_ms"], u["end_ms"])] = u["tone_hz"]
    ok, total = defaultdict(int), defaultdict(int)
    for split in ("train", "eval"):
        audio, offsets, sr, rows = load_split(args.out, split)
        for r in rows:
            expected = truth.get((r["episode_id"], r["start_ms"], r["end_ms"]))
            got = dominant_hz(clip_audio(audio, offsets, r["index"]), sr)
            total[r["show"]] += 1
            if expected is not None and abs(got - expected) <= 5.0:
                ok[r["show"]] += 1
    print(f"{'show':<16} {'aligned':>8} {'total':>6}")
    for show in sorted(total):
        print(f"{show:<16} {ok[show]:>8} {total[show]:>6}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary"); s.add_argument("--out", type=Path, default=Path("out"))
    c = sub.add_parser("clips"); c.add_argument("--out", type=Path, default=Path("out"))
    c.add_argument("--split", default="train"); c.add_argument("--show"); c.add_argument("--limit", type=int, default=20)
    a = sub.add_parser("alignment"); a.add_argument("--out", type=Path, default=Path("out"))
    a.add_argument("--source", type=Path, default=Path("data/source"))
    args = p.parse_args(argv)
    {"summary": cmd_summary, "clips": cmd_clips, "alignment": cmd_alignment}[args.cmd](args)


if __name__ == "__main__":
    main()
