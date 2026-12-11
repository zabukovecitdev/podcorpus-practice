"""Generates the synthetic source used in this exercise (see docs/FIXTURE.md).

    python -m podcorpus.fixture data/source

Deterministic: the same seed always produces byte-identical files.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class ShowSpec:
    show: str
    sample_rate: int
    speakers: tuple[str, ...]
    episodes: tuple[tuple[str, str, str], ...]  # (episode_id, language, license)


DEFAULT_SHOWS = (
    ShowSpec("morning_brief", 16_000, ("spk_ada", "spk_ben"),
             (("mb_001", "en", "owned"), ("mb_002", "en", "owned"), ("mb_003", "en", "owned"))),
    ShowSpec("deep_dive", 16_000, ("spk_cal", "spk_dee", "spk_eli", "spk_fay"),
             (("dd_001", "en-GB", "licensed"), ("dd_002", "en-GB", "licensed"), ("dd_003", "en-GB", "licensed"))),
    ShowSpec("night_shift", 44_100, ("spk_gus", "spk_hal", "spk_ivy"),
             (("ns_001", "en", "licensed"), ("ns_002", "en", "licensed"), ("ns_003", "en", "licensed"))),
    ShowSpec("cafe_talk", 16_000, ("spk_jo", "spk_kim"),
             (("cafe_001", "en", "owned"), ("cafe_002", "fr", "owned"), ("cafe_003", "en", "owned"))),
    ShowSpec("open_mic", 16_000, ("spk_lou", "spk_max", "spk_ned"),
             (("om_001", "en", "owned"), ("om_002", "en", "unknown"))),
)

_EN_WORDS = ("today we are talking about the new release and what it means for small teams "
             "honestly I think the hardest part is getting the data right before anything else "
             "let me push back on that a little because the numbers tell a different story").split()
_FR_WORDS = ("aujourd'hui nous parlons de la nouvelle version et de ce que cela change pour "
             "les petites équipes franchement le plus difficile c'est d'avoir les bonnes données").split()
_BACKCHANNELS = ("Yeah.", "Mm-hmm.", "Right.", "Um, okay.", "Sure.")


def _sentence(rng, words, n_words) -> str:
    picked = [words[i] for i in rng.integers(0, len(words), n_words)]
    s = " ".join(picked)
    return s[0].upper() + s[1:] + rng.choice([".", "?", "!", ", you know."])


def _render_episode(rng, spec: ShowSpec, episode_id: str, language: str, n_utts: int):
    sr = spec.sample_rate
    tones = rng.choice(np.arange(180, 960, 15), size=n_utts, replace=False)
    kinds = ["normal"] * n_utts
    special = rng.choice(n_utts, size=5, replace=False)
    kinds[special[0]] = "short"
    kinds[special[1]] = "short"
    kinds[special[2]] = "clipped"
    kinds[special[3]] = "quiet"
    if episode_id.endswith("_002"):
        kinds[special[4]] = "long"

    utterances, pieces = [], []
    t_ms = int(rng.integers(500, 1500))
    pieces.append(np.zeros(t_ms * sr // 1000))
    for i in range(n_utts):
        kind = kinds[i]
        if kind == "short":
            dur_ms = int(rng.integers(250, 900))
            text = str(rng.choice(_BACKCHANNELS)) if language.startswith("en") else "Oui."
        elif kind == "long":
            dur_ms = int(rng.integers(21_000, 24_000))
            text = _sentence(rng, _EN_WORDS, 45)
        else:
            dur_ms = int(rng.integers(1_200, 6_500))
            text = _sentence(rng, _EN_WORDS if language.startswith("en") else _FR_WORDS,
                             max(3, dur_ms // 400))
        amp = {"clipped": 1.6, "quiet": 0.004}.get(kind, float(rng.uniform(0.2, 0.5)))

        n = (dur_ms * sr) // 1000
        t = np.arange(n) / sr
        wave = amp * np.sin(2 * np.pi * float(tones[i]) * t)
        fade = min(n // 2, int(0.01 * sr))
        if fade:
            ramp = np.linspace(0.0, 1.0, fade)
            wave[:fade] *= ramp
            wave[-fade:] *= ramp[::-1]
        pieces.append(wave)
        utterances.append({
            "start_ms": t_ms, "end_ms": t_ms + dur_ms, "text": text,
            "speaker": str(rng.choice(spec.speakers)),
            "confidence": round(float(rng.uniform(0.8, 0.99)), 3),
            "tone_hz": float(tones[i]),
        })
        gap_ms = int(rng.integers(300, 1_000))
        pieces.append(np.zeros(gap_ms * sr // 1000))
        t_ms += dur_ms + gap_ms

    signal = np.concatenate(pieces)
    signal = signal + rng.normal(0.0, 0.002, size=signal.shape)
    pcm = (np.clip(signal, -1.0, 32767 / 32768) * 32768).astype(np.int16)
    return pcm, utterances


def make_fixture(out_dir: Path, shows=DEFAULT_SHOWS, seed: int = 7, n_utts: int = 12) -> Path:
    out_dir = Path(out_dir)
    (out_dir / "episodes").mkdir(parents=True, exist_ok=True)
    (out_dir / "ground_truth").mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    catalog = []
    for spec in shows:
        for n, (episode_id, language, license_) in enumerate(spec.episodes, start=1):
            pcm, utterances = _render_episode(rng, spec, episode_id, language, n_utts)
            rel = f"episodes/{episode_id}.npz"
            np.savez_compressed(out_dir / rel, pcm=pcm, sample_rate=np.int64(spec.sample_rate))
            with open(out_dir / "ground_truth" / f"{episode_id}.json", "w", encoding="utf-8") as f:
                json.dump({"episode_id": episode_id, "sample_rate": spec.sample_rate,
                           "utterances": utterances}, f, indent=1, ensure_ascii=False)
            catalog.append({"episode_id": episode_id, "show": spec.show,
                            "title": f"{spec.show.replace('_', ' ').title()} #{n}",
                            "language": language, "license": license_, "audio_path": rel})
    with open(out_dir / "catalog.json", "w", encoding="utf-8") as f:
        json.dump({"episodes": catalog}, f, indent=2)
    return out_dir


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, nargs="?", default=Path("data/source"))
    p.add_argument("--seed", type=int, default=7)
    args = p.parse_args(argv)
    make_fixture(args.out, seed=args.seed)
    print(f"fixture written to {args.out}")


if __name__ == "__main__":
    main()
