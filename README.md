# AI Data Assessment (practice): podcorpus ingestion pipeline

> Practice exercise modelled on the format of a 90-minute "triage the tickets"
> data-pipeline assessment. Original content; not the real assessment.

## The brief

`podcorpus` is an existing Python pipeline that turns a podcast source's episodes
into a speech-recognition training dataset (`out/train.*`, `out/eval.*`).
The dataset it produced (v3) has gone to the modelling and data teams, and they have
filed tickets against it: see **[TICKETS.md](TICKETS.md)**.

Your task:

1. **Triage every ticket.** For each: verdict (real bug / duplicate of another
   ticket / not a bug / needs more info), root cause with file and line references,
   and priority.
2. **Find the root causes and fix what matters most**, without breaking existing
   behaviour. Several tickets may share one root cause.
3. **One commit per root cause**, each with a test that **fails on the original code
   and passes on yours**.

The specifications in `docs/` are the source of truth. `docs/ASR_API.md` describes an
external vendor's contract, which you cannot change (`podcorpus/asr_service.py`
simulates that vendor; do not edit it to make problems go away).

A green test suite does not mean the output is right.

**Time limit: 90 minutes.** Start a timer when you open TICKETS.md.
You can use any AI tools. Prioritise: a thorough fix of the important issues beats
a superficial pass on all of them.

## Deliverables

* `TRIAGE.md` at the repo root: one short note per ticket
  (verdict, root cause with `file:line`, what you changed or why not).
* Commits: one per root cause, each with its test.

## Setup (do this before starting the timer)

Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # numpy + pytest
python -m podcorpus.fixture data/source     # generate the source (≈30 MB, deterministic)
pytest -q                          # should be green
```

## Running the pipeline and looking at the output

```bash
python -m podcorpus.pipeline --source data/source --out out
python -m podcorpus.inspect_dataset summary   --out out
python -m podcorpus.inspect_dataset clips     --out out --split train --show night_shift
python -m podcorpus.inspect_dataset alignment --out out --source data/source
```

The output is plain `.npz` + `.jsonl`; poking at it directly in a Python shell
is encouraged:

```python
import numpy as np, json
z = np.load("out/train.npz"); rows = [json.loads(l) for l in open("out/train.jsonl")]
clip0 = z["audio"][z["offsets"][0]:z["offsets"][1]]
```

## Repository map

```
docs/SPEC.md            dataset specification (source of truth)
docs/ASR_API.md         vendor ASR contract (cannot change)
docs/FIXTURE.md         how the synthetic source works
podcorpus/pipeline.py   orchestration
podcorpus/source.py     catalog + eligibility + audio loading
podcorpus/audio.py      resampling and level helpers
podcorpus/asr_client.py our client for the vendor API
podcorpus/asr_service.py  the vendor (simulated)  <- do not modify
podcorpus/segment.py    cutting clips from episode audio
podcorpus/text.py       transcript normalisation
podcorpus/quality.py    quality filters
podcorpus/split.py      train/eval assignment
podcorpus/writer.py     output layout
podcorpus/inspect_dataset.py  tools to look at the output
tests/                  the existing (green) suite
```
