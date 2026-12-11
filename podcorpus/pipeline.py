"""End-to-end build: source episodes -> train/eval dataset.

    python -m podcorpus.pipeline --source data/source --out out
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from .asr_client import AsrClient
from .asr_service import FakeASRService
from .audio import resample
from .config import Config
from .quality import reject_reason
from .segment import cut_clips
from .source import is_eligible, load_catalog, load_episode
from .split import assign_split
from .text import normalize
from .writer import write_split, write_stats


def build(source_dir: Path, out_dir: Path, cfg: Config = Config(), service=None, sleep=None) -> dict:
    source_dir, out_dir = Path(source_dir), Path(out_dir)
    service = service or FakeASRService(source_dir)
    client_kwargs = {"max_retries": cfg.asr_max_retries}
    if sleep is not None:
        client_kwargs["sleep"] = sleep
    client = AsrClient(service, **client_kwargs)

    splits: dict[str, list] = {"train": [], "eval": []}
    skipped_episodes: list[str] = []
    rejects: dict[str, Counter] = defaultdict(Counter)

    for entry in load_catalog(source_dir):
        if not is_eligible(entry, cfg):
            skipped_episodes.append(entry["episode_id"])
            continue

        ep = load_episode(source_dir, entry)
        # SPEC §3: everything downstream works at the output rate. Keep the
        # episode's sample_rate in step with its audio.
        ep.audio = resample(ep.audio, ep.sample_rate, cfg.target_sr)
        ep.sample_rate = cfg.target_sr

        segments = client.transcribe(ep.episode_id)
        for clip in cut_clips(ep, ep.audio, ep.sample_rate, segments):
            clip.text = normalize(clip.text)
            reason = reject_reason(clip, cfg)
            if reason:
                rejects[clip.show][reason] += 1
                continue
            splits[assign_split(clip, cfg)].append(clip)

    for name, clips in splits.items():
        write_split(out_dir, name, clips, cfg.target_sr)

    stats = {
        "clips": {name: len(clips) for name, clips in splits.items()},
        "skipped_episodes": skipped_episodes,
        "rejects": {show: dict(c) for show, c in rejects.items()},
    }
    write_stats(out_dir, stats)
    return stats


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=Path("data/source"))
    p.add_argument("--out", type=Path, default=Path("out"))
    args = p.parse_args(argv)
    stats = build(args.source, args.out)
    print(f"train={stats['clips']['train']} eval={stats['clips']['eval']} "
          f"skipped_episodes={len(stats['skipped_episodes'])} -> {args.out}")


if __name__ == "__main__":
    main()
