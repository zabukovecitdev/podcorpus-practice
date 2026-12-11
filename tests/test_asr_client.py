import json

import pytest

from podcorpus.asr_client import AsrClient, TranscriptionError
from podcorpus.asr_service import FakeASRService, Response


def _truth(source, episode_id):
    return json.loads((source / "ground_truth" / f"{episode_id}.json").read_text())["utterances"]


def test_transcribe_follows_pagination(small_source):
    service = FakeASRService(small_source, transient_failures=False, page_size=3)
    segments = AsrClient(service).transcribe("al_001")
    truth = _truth(small_source, "al_001")
    assert [s.start_ms for s in segments] == [u["start_ms"] for u in truth]
    assert len(service.calls) == 3  # 8 utterances, page size 3


def test_unknown_episode_raises(small_source):
    with pytest.raises(TranscriptionError):
        AsrClient(FakeASRService(small_source)).transcribe("nope_999")


class _FlakyOnce:
    """Returns 503 once, then delegates."""

    def __init__(self, inner):
        self.inner, self.failed = inner, False

    def get(self, path, params=None):
        if not self.failed:
            self.failed = True
            return Response(503, headers={"Retry-After": "2"})
        return self.inner.get(path, params)


def test_retries_on_503_and_honours_retry_after(small_source):
    sleeps = []
    service = _FlakyOnce(FakeASRService(small_source, transient_failures=False))
    segments = AsrClient(service, sleep=sleeps.append).transcribe("al_001")
    assert sleeps == [2.0]
    assert len(segments) == len(_truth(small_source, "al_001"))


def test_gives_up_after_max_retries(small_source):
    class AlwaysDown:
        def get(self, path, params=None):
            return Response(503, headers={"Retry-After": "0"})

    with pytest.raises(TranscriptionError):
        AsrClient(AlwaysDown(), max_retries=2, sleep=lambda s: None).transcribe("al_001")


class _FailsOnceOnLaterPage:
    """503 the first time a page other than the first is requested."""

    def __init__(self, inner):
        self.inner, self.failed = inner, False

    def get(self, path, params=None):
        if params and params.get("cursor") and not self.failed:
            self.failed = True
            return Response(503, headers={"Retry-After": "0"})
        return self.inner.get(path, params)


def test_retry_mid_listing_does_not_duplicate_segments(small_source):
    service = _FailsOnceOnLaterPage(FakeASRService(small_source, transient_failures=False, page_size=3))
    segments = AsrClient(service, sleep=lambda s: None).transcribe("al_001")
    truth = _truth(small_source, "al_001")
    assert [(s.start_ms, s.end_ms) for s in segments] == [(u["start_ms"], u["end_ms"]) for u in truth]
