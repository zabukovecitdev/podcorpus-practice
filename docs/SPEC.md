# podcorpus dataset specification (v3)

This document is the source of truth for what the pipeline must produce.
Where the code and this document disagree, the document wins.

## 1. Purpose

Build an English speech-recognition training set from a podcast source.
Each output example ("clip") is one utterance of one speaker, with its transcript.

## 2. Source eligibility

The source publishes a catalog (`catalog.json`) and one audio file per episode.

An episode is **eligible** only if both hold:

* `language` is English: exactly `en`, or a regional English tag `en-*` (e.g. `en-GB`).
  Episodes in any other language are excluded, even if the show is otherwise English.
* `license` is `owned` or `licensed`. Anything else (including `unknown`) is excluded.

Ineligible episodes are listed in `stats.json` under `skipped_episodes`.

## 3. Audio

* Source audio is 16-bit PCM, mono, at the show's native sample rate
  (16 kHz for most shows; some shows record at 44.1 kHz).
* All output audio is **float32 mono at 16 000 Hz**, in [-1.0, 1.0].
  Audio at any other rate is resampled before anything else is done with it.

## 4. Segmentation and transcripts

* Utterance boundaries and transcripts come from the vendor ASR service
  (see `ASR_API.md`). Each ASR segment produces at most one clip.
* A clip covers exactly the samples in `[start_ms, end_ms)` of the episode,
  at the output sample rate. A clip therefore has exactly
  `(end_ms - start_ms) * 16` samples.
* `clip_id` is `<episode_id>_<n>` where `n` is the zero-padded 4-digit index of
  the segment in the ASR listing for that episode.
* Every utterance appears in the dataset at most once.
* Transcripts are normalised: lower-cased, punctuation replaced by spaces
  (apostrophes kept), whitespace collapsed.

## 5. Quality filters

A clip is dropped (and counted in `stats.json` under `rejects`) if any of:

| Filter        | Rule                                                             |
|---------------|------------------------------------------------------------------|
| empty_audio   | the clip has no samples                                          |
| empty_text    | the normalised transcript is empty                               |
| too_short     | `end_ms - start_ms` < **1.0 s**                                  |
| too_long      | `end_ms - start_ms` > **20.0 s**                                 |
| clipped       | more than 0.1 % of samples have `abs(x) >= 0.999`                |
| too_quiet     | RMS level below **-40 dBFS**                                     |

Short backchannels ("yeah", "mm-hmm") are deliberately excluded by `too_short`:
they hurt the models more than they help.

## 6. Train / eval split

* The dataset has two splits: `train` and `eval` (≈20 % of speakers).
* Splits are assigned **per speaker**: all clips of a speaker go to the same split.
  No speaker may appear in both splits. (The eval set measures generalisation to
  unseen voices.)
* Assignment must be **stable**: building from the same source must put every
  speaker in the same split on every run, on every machine. The bucket is:

  ```
  bucket = int(sha1(speaker_id.encode("utf-8")).hexdigest()[:8], 16) % 100
  split  = "eval" if bucket < 20 else "train"
  ```

## 7. Output layout

```
out/
  train.npz     audio:   float32[total_samples]  all clips concatenated
                offsets: int64[n_clips + 1]      clip i = audio[offsets[i]:offsets[i+1]]
                sample_rate: int64 scalar (16000)
  train.jsonl   one JSON object per clip, line i describes clip i
  eval.npz      as above
  eval.jsonl
  stats.json    clip counts, skipped episodes, rejects per show and reason
```

Manifest fields: `index, clip_id, episode_id, show, speaker_id, start_ms, end_ms,
duration_ms, num_samples, text, audio_sha1`.
