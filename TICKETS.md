# Tickets filed against dataset v3

---

### DATA-101: Eval WER is far too good to be true
*Reporter: Priya (modelling) · Severity: high*

The model trained on v3 gets 3.1 % WER on v3 eval, vs ~9 % on our internal held-out
set. Nothing about the model changed. I spot-checked and recognised the same
voices in eval that I'd heard in train (e.g. `spk_ada`, `spk_kim`). Is the eval set
contaminated?

---

### DATA-102: Rebuilding v3 gave a different eval set
*Reporter: Marco (data eng) · Severity: medium*

I rebuilt v3 from the same source snapshot on the CI box to check reproducibility.
`eval.jsonl` came out with 41 clips; my laptop build had 24. No code or data
changes between the two. We need the eval set to be stable to compare models
across releases.

---

### DATA-103: Night Shift transcripts don't match the audio
*Reporter: Lena (QA listening panel) · Severity: high*

Every Night Shift clip we listened to is wrong: the audio is from a different part
of the episode than the transcript, and the clips are way longer than the
`duration_ms` in the manifest. Other shows sound fine.

---

### DATA-104: Night Shift is badly under-represented
*Reporter: Priya (modelling) · Severity: medium*

Night Shift has three eligible episodes of similar length to the other shows, but
contributes about half as many clips as Morning Brief or Deep Dive. Could we
loosen the quality filters for this show? Its recordings are probably just noisier.

---

### DATA-105: Same utterance appears several times
*Reporter: Tomás (data eng) · Severity: high*

`train.jsonl` has clips with different `clip_id`s but identical `audio_sha1` and text,
e.g. `mb_002_0001`, `mb_002_0006`, `mb_002_0016`. Also `dd_001_0012` / `dd_001_0022`.
Could we add a dedup step by `audio_sha1` before writing?

---

### DATA-106: Lots of sub-second clips ("yeah", "sure", "right")
*Reporter: Priya (modelling) · Severity: medium*

I'm seeing ~30 clips under one second, almost all single-word backchannels.
I thought we filtered those out.

---

### DATA-107: Episode cafe_002 is missing from the dataset
*Reporter: Sam (content partnerships) · Severity: medium*

Café Talk episode 2 is not in the dataset at all, while episodes 1 and 3 are.
We have full rights to Café Talk (license `owned`). Please make sure every episode
we own ends up in the training data.

---

### DATA-108: Data loader warning: clip length doesn't match duration_ms
*Reporter: Hiro (training infra) · Severity: low*

Our loader validates `num_samples == duration_ms * 16` and logs a warning on
mismatch. It warns on every single v3 clip (usually by 1 sample, but by a lot
for Night Shift). Not blocking training, but the log noise is hiding real problems.
