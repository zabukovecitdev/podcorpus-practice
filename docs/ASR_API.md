# Transcribely ASR API v2: integration contract

Transcribely is a third-party vendor. We cannot change their API or its behaviour.
In this repository the service is simulated in-process by
`podcorpus/asr_service.py`; treat that module as the vendor's server.

## List segments

```
GET /v2/episodes/{episode_id}/segments[?cursor=<cursor>]
```

Returns the diarised, time-aligned transcript of an episode, **paginated**.

### 200 OK

```json
{
  "episode_id": "mb_001",
  "segments": [
    {"start_ms": 812, "end_ms": 4377, "text": "Today we are...", "speaker": "spk_ada", "confidence": 0.93}
  ],
  "next_cursor": "bWJfMDAxOjU="
}
```

* Segments are returned in chronological order. Concatenating all pages, in order,
  gives the full listing for the episode. Each segment appears in exactly one page.
* `start_ms` / `end_ms` are integer milliseconds from the start of the episode audio.
  The interval is **half-open**: `start_ms` is inclusive, `end_ms` is exclusive.
* `speaker` is a stable, global speaker identifier from Transcribely's voice registry:
  the same person has the same id across all episodes and shows.
* `next_cursor` is an opaque string. Pass it as `cursor` to get the next page.
  It is `null` on the last page.

### Errors

| Status | Meaning | Client behaviour |
|--------|---------|------------------|
| 400 | malformed request or invalid cursor | do not retry |
| 404 | unknown episode | do not retry |
| 429 | rate limited | retry after `Retry-After` seconds |
| 500, 502, 503, 504 | transient server error | retry after `Retry-After` seconds if present, otherwise exponential backoff |

### Retries and cursors

* A failed request has **no side effects**. Retrying the identical request
  (same path, same `cursor`) is safe and returns the same page.
* Cursors stay valid for 24 hours, including across transient errors.
* Clients should give up after 5 consecutive failed attempts for the same request.
