"""Client for the vendor ASR service. See docs/ASR_API.md for the contract."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable


class TranscriptionError(RuntimeError):
    pass


@dataclass(frozen=True)
class AsrSegment:
    start_ms: int
    end_ms: int
    text: str
    speaker: str
    confidence: float


class AsrClient:
    RETRYABLE = frozenset({429, 500, 502, 503, 504})

    def __init__(self, service, *, max_retries: int = 5, sleep: Callable[[float], None] = time.sleep):
        self._service = service
        self._max_retries = max_retries
        self._sleep = sleep

    def transcribe(self, episode_id: str) -> list[AsrSegment]:
        path = f"/v2/episodes/{episode_id}/segments"
        segments: list[AsrSegment] = []
        cursor: str | None = None
        attempts = 0

        while True:
            params = {"cursor": cursor} if cursor else {}
            resp = self._service.get(path, params)

            if resp.status == 200:
                attempts = 0
                segments.extend(AsrSegment(**s) for s in resp.body["segments"])
                cursor = resp.body.get("next_cursor")
                if cursor is None:
                    return segments
                continue

            if resp.status in self.RETRYABLE and attempts < self._max_retries:
                attempts += 1
                self._sleep(self._retry_delay(resp, attempts))
                # The failed request may have left the cursor in a bad state;
                # restart the listing from the beginning to be safe.
                cursor = None
                continue

            raise TranscriptionError(
                f"ASR request for {episode_id} failed with HTTP {resp.status}: {resp.body}"
            )

    @staticmethod
    def _retry_delay(resp, attempt: int) -> float:
        header = resp.headers.get("Retry-After")
        if header is not None:
            return float(header)
        return float(min(2 ** attempt, 30))
