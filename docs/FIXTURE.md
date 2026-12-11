# The synthetic source

So that this exercise runs offline and in seconds, the "podcast source" is generated:

```
python -m podcorpus.fixture data/source
```

* `data/source/catalog.json` and `data/source/episodes/*.npz` are what the source publishes.
  Each `.npz` has `pcm` (int16) and `sample_rate`.
* `data/source/ground_truth/*.json` is the **vendor's** backing data, served through
  `FakeASRService`. The pipeline must not read it directly.

Each utterance is rendered as a pure tone; its frequency (`tone_hz` in the ground
truth) identifies it, standing in for "what was said". So you can check that a clip
contains the utterance its transcript claims by measuring the clip's dominant
frequency. `python -m podcorpus.inspect_dataset alignment` does exactly that.

Some utterances are deliberately bad (clipped, very quiet, very short, very long)
so the quality filters have something to do.
