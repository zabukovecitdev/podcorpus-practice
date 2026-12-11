"""Transcript normalisation (SPEC §4)."""
from __future__ import annotations

import re

_PUNCT = re.compile(r"[^\w\s']")
_SPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    text = _PUNCT.sub(" ", text.lower())
    return _SPACE.sub(" ", text).strip()
