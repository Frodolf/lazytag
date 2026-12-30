"""Modellantworten sind untrusted — Tags vor Aufnahme in die Prüfdatei prüfen."""

from __future__ import annotations

import re

from lazytag.analysis.types import AnalysisResult, SuggestedTag

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_MAX_TAG_LEN = 120  # Zeichen; IPTC-Bytes prüft iptc.py vor apply


def normalize_tag(text: str) -> str | None:
    cleaned = text.strip()
    if not cleaned or _CONTROL_CHARS.search(cleaned):
        return None
    if len(cleaned) > _MAX_TAG_LEN:
        cleaned = cleaned[:_MAX_TAG_LEN].strip()
    return cleaned or None


def limit_and_validate_tags(
    tags: list[SuggestedTag],
    *,
    max_tags: int,
) -> AnalysisResult:
    seen: set[str] = set()
    out: list[SuggestedTag] = []
    for item in tags:
        norm = normalize_tag(item.text)
        if norm is None:
            continue
        key = norm.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(SuggestedTag(text=norm, from_gps_hint=item.from_gps_hint))
        if len(out) >= max_tags:
            break
    return AnalysisResult(tags=out)