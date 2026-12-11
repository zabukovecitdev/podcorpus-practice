# ANSWER KEY: podcorpus practice assessment

**Spoiler. Do the 90-minute exercise first, then compare.**

Line numbers refer to the original code (`main`).

## Summary

| Ticket | Verdict | Root cause | Priority |
|---|---|---|---|
| DATA-101 Eval WER too good | Real bug | RC1 split keyed on `clip_id`, not speaker | P0 |
| DATA-102 Different eval set on rebuild | Real bug | RC2 `hash()` is salted per process | P1 |
| DATA-103 Night Shift audio ≠ transcript | Real bug | RC3 sample rate not updated after resample | P0 |
| DATA-104 Night Shift under-represented | Duplicate of DATA-103 (same root cause). Loosening filters is the wrong fix | RC3 | (P0 via RC3) |
| DATA-105 Duplicate utterances | Real bug. Dedup by sha1 would hide the symptom only | RC4 ASR retry resets the cursor | P0/P1 |
| DATA-106 Sub-second clips | Real bug (config ≠ spec) | RC5 `min_clip_ms = 100` | P2 |
| DATA-107 cafe_002 missing | **Not a bug**: works as specified | cafe_002 is `language: fr`; SPEC §2 excludes non-English | close |
| DATA-108 Length ≠ duration_ms | Real bug (two causes) | RC6 `end + 1` off-by-one; the large Night Shift mismatch is RC3 | P3 |

Six root causes, eight tickets. In 90 minutes a strong run fixes RC1, RC3 and RC4
thoroughly, probably RC2 and RC5 (each a one-liner), triages everything, and explains
why DATA-107 is closed and DATA-104 is a duplicate.

---

## RC1: Train/eval split is per clip, not per speaker (DATA-101)

* **Where:** `podcorpus/split.py:10`: `bucket_of(clip.clip_id)`.
* **Spec:** SPEC §6: assignment is per speaker; no speaker in both splits.
* **Evidence:** 12 of 14 speakers are in both `train.jsonl` and `eval.jsonl`.
  Eval measures memorised voices, hence the WER that is "too good".
* **Fix:** key on `clip.speaker_id`.
* **Test:** `tests/test_split_by_speaker.py`: many clips, 5 speakers, assert each speaker gets exactly one split.
* **Side effects:** the existing `test_eval_fraction_roughly_matches_config` asserted
  the per-*clip* fraction with only 7 speakers, which was the wrong rule. Changed it to many speakers.
  `test_pipeline` assumed the eval split is never empty (`np.abs(audio).max()` on an empty
  array); made it tolerate an empty split. Mention these in the commit: a reviewer must see
  that you changed a test on purpose, not to make it pass.

## RC2: Bucket uses salted `hash()` (DATA-102)

* **Where:** `podcorpus/utils.py:10`: `hash(key) % buckets`.
* **Spec:** SPEC §6 gives the exact formula: `int(sha1(key)[:8], 16) % 100`.
* **Evidence:** `PYTHONHASHSEED=1` vs `=2` builds give 41 vs 24 eval clips.
* **Fix:** implement the spec formula with `hashlib.sha1`.
* **Test:** `tests/test_bucket_stable.py`: known values from the formula, plus
  subprocesses with different `PYTHONHASHSEED` must agree. Note that a test that
  calls `bucket_of` twice in one process (like the original `test_assign_split_is_deterministic`)
  can never catch this.
* RC1 and RC2 are separate root causes in neighbouring code, so they get separate commits.

## RC3: Clips cut at 44.1 kHz positions from 16 kHz audio (DATA-103, DATA-104, part of DATA-108)

* **Where:** `podcorpus/pipeline.py:41` resamples `ep.audio` but leaves `ep.sample_rate` at
  44100; `pipeline.py:44` passes `ep.sample_rate` into `cut_clips`.
* **Spec:** SPEC §3 (all audio at 16 kHz before anything else), §4 (exactly `(end-start)*16` samples).
* **Evidence:** `inspect_dataset alignment` shows night_shift 0/23 aligned; `clips --show night_shift`
  shows `samples ≈ 44.1 × dur_ms`; `stats.json` shows night_shift `empty_audio=21`: indices past
  the end of the (shorter) 16 kHz array give empty slices. That empty-slice rejection is the
  under-representation in DATA-104. It has nothing to do with noisy recordings, so loosening
  filters (the reporter's suggestion) would be wrong.
* **Fix:** set `ep.sample_rate = cfg.target_sr` after resampling (or have resampling return a new Episode).
* **Test:** `tests/test_resampled_shows.py`: builds a one-episode 44.1 kHz fixture and checks
  every clip's length and dominant frequency against ground truth. The existing pipeline test
  only used 16 kHz shows, which is why the suite was green.

## RC4: ASR client restarts pagination on retry but keeps collected pages (DATA-105)

* **Where:** `podcorpus/asr_client.py:53`: `cursor = None` in the retry branch.
* **Contract:** `docs/ASR_API.md`: failed requests have no side effects, retrying the
  identical request is safe, and cursors stay valid across transient errors. The comment
  justifying the reset contradicts the contract.
* **Evidence:** ~90 rows share an `audio_sha1` with another row; duplicates have *different* `clip_id`s
  because the index runs over the duplicated listing. Affected episodes are exactly those that hit a 503
  (`FakeASRService.calls` shows the restart).
* **Fix:** on a retryable error, sleep and re-issue the same request (keep `cursor`).
* **Why not dedup by `audio_sha1`** (the ticket's suggestion): it hides the symptom, leaves the
  `clip_id`s wrong (they no longer match the vendor's segment index, as SPEC §4 requires), wastes vendor quota,
  and would also wrongly merge genuinely identical audio.
* **Test:** `test_retry_mid_listing_does_not_duplicate_segments`: a wrapper returns 503 once on
  a *non-first* page. The existing retry test failed on the *first* page, where restarting from
  `None` happens to be harmless. That is why it passed.

## RC5: Minimum clip duration is 0.1 s instead of 1 s (DATA-106)

* **Where:** `podcorpus/config.py:16`: `min_clip_ms: int = 100  # 1 s`.
* **Spec:** SPEC §5: too_short < 1.0 s, and backchannels are deliberately excluded.
* **Fix:** `1_000`.
* **Test:** add 600 ms and 999 ms cases (→ too_short) and a 1000 ms case (→ kept) to
  `test_quality.py`. The existing 50 ms case passes with either value.

## RC6: Off-by-one: ASR `end_ms` treated as inclusive (DATA-108)

* **Where:** `podcorpus/segment.py:33`: `end = ms_to_sample(seg.end_ms, sr) + 1`.
* **Contract/spec:** ASR_API.md: intervals are half-open; SPEC §4: exactly `(end-start)*16` samples.
* **Fix:** drop the `+ 1`.
* **Test:** tighten `tests/test_segment.py:26`. Its `<= 1  # allow rounding` tolerance was hiding exactly this bug.
* Low priority (one sample of noise per clip), but it's cheap. The large Night Shift
  mismatches in this ticket are RC3.

## DATA-107: not a bug

`catalog.json` lists `cafe_002` with `"language": "fr"`. SPEC §2: only `en` / `en-*`
episodes are eligible, "even if the show is otherwise English". `stats.json` lists it under
`skipped_episodes`. Licence is irrelevant here. Reply to the reporter with the spec reference;
no code change. If the business wants French data, that is a spec change, not a bug fix.
(`om_002` is also skipped, for `license: unknown`. That is also correct.)

## Things that are correct (red herrings worth not touching)

* `asr_service.py`: it's the vendor; don't "fix" its 503s.
* The clipped / too_quiet / too_long rejects: the fixture contains those utterances on purpose.
* Text normalisation (lower-case, no punctuation) is what SPEC §4 asks for.

## Self-grading checklist

* [ ] Read SPEC + ASR_API before touching code
* [ ] Reproduced each issue from the output (inspect tool / numpy / jq), not just by reading code
* [ ] DATA-104 identified as the same root cause as DATA-103, and the filter-loosening suggestion rejected
* [ ] DATA-105 fixed at the cause (client), not with dedup
* [ ] DATA-107 closed with a spec reference
* [ ] Every fix has a test that fails on the original code (check: `git stash` the fix, run the test)
* [ ] Any edits to existing tests explained in the commit message
* [ ] One commit per root cause; suite green at every commit
* [ ] Re-ran the pipeline after fixing and looked at the output again

## Patches

`patches/` contains the reference fixes as `git format-patch` files, one per root
cause. To apply them to a fresh copy: `git am /path/to/patches/*.patch`.
