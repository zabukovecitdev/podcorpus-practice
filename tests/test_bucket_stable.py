import os
import subprocess
import sys

from podcorpus.utils import bucket_of


def test_bucket_matches_spec_formula():
    # SPEC §6: int(sha1(key)[:8], 16) % 100
    assert bucket_of("spk_ada") == 72
    assert bucket_of("spk_cal") == 9


def test_bucket_is_stable_across_processes():
    code = "from podcorpus.utils import bucket_of; print([bucket_of(f'spk_{i}') for i in range(50)])"
    outs = set()
    for seed in ("1", "2", "3"):
        env = {**os.environ, "PYTHONHASHSEED": seed}
        outs.add(subprocess.run([sys.executable, "-c", code], env=env, capture_output=True,
                                text=True, check=True).stdout)
    assert len(outs) == 1
