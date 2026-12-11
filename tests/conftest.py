from pathlib import Path

import pytest

from podcorpus.fixture import ShowSpec, make_fixture

SMALL_SHOWS = (
    ShowSpec("alpha", 16_000, ("spk_a1", "spk_a2"), (("al_001", "en", "owned"), ("al_002", "en", "owned"))),
    ShowSpec("beta", 16_000, ("spk_b1", "spk_b2"), (("be_001", "en-US", "licensed"),)),
)


@pytest.fixture(scope="session")
def small_source(tmp_path_factory) -> Path:
    return make_fixture(tmp_path_factory.mktemp("source"), shows=SMALL_SHOWS, seed=1, n_utts=8)
