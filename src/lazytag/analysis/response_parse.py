"""JSON aus Modelltext extrahieren (Markdown-Fences, Freitext)."""

from __future__ import annotations

import json
import re

from lazytag.analysis.types import SuggestedTag

_TRAILING_COMMA_RE = re.compile(r",(\s*[}\]])")
_TAG_OBJECT_RE = re.compile(
    r'\{\s*"tag"\s*:\s*"(?P<tag>(?:\\.|[^"\\])*)"\s*'
    r"(?:,\s*\"ort_aus_gps\"\s*:\s*(?P<gps>true|false))?\s*\}",
    re.IGNORECASE,
)


def parse_tags_from_model_text(text: str) -> list[SuggestedTag]:
    """
    Erwartet bevorzugt ein JSON-Array von Strings oder Objekten mit "tag".
    Bei LLM-GPS-Hinweis markiert optional "ort_aus_gps": true.
    """
    text = text.strip()
    if not text:
        return []

    candidates: list[str] = [text]
    fenced = re.findall(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    candidates.extend(fenced)
    candidates.extend(_balanced_array_slices(text))
    # Längere Kandidaten zuerst — vermeidet zu kurze Regex-Treffer wie "[]".
    candidates.sort(key=len, reverse=True)

    for chunk in candidates:
        data = _loads_lenient(chunk.strip())
        if data is None:
            continue
        tags = _tags_from_parsed_json(data)
        if tags:
            return tags

    # Einzelne Tag-Objekte aus dem Text kitzeln (z. B. bei kaputtem Array-Rahmen).
    object_tags = _tags_from_object_regex(text)
    if object_tags:
        return object_tags

    # Nur wenn es nicht nach JSON aussieht: einfache Zeilenliste.
    if _looks_like_json_payload(text):
        return []

    lines = [ln.strip(" •-\t") for ln in text.splitlines() if ln.strip()]
    return [SuggestedTag(text=ln) for ln in lines[:10] if ln and not ln.startswith(("{", "["))]


def _looks_like_json_payload(text: str) -> bool:
    t = text.lstrip()
    return t.startswith(("[", "{")) or '"tag"' in text


def _balanced_array_slices(text: str) -> list[str]:
    """Vollständige `[...]`-Blöcke per Klammerzählung (kein zu kurzes Non-Greedy-Match)."""
    out: list[str] = []
    i = 0
    while i < len(text):
        if text[i] != "[":
            i += 1
            continue
        depth = 0
        for j in range(i, len(text)):
            ch = text[j]
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    out.append(text[i : j + 1])
                    i = j + 1
                    break
        else:
            break
    return out


def _loads_lenient(chunk: str) -> object | None:
    for attempt in (chunk, _TRAILING_COMMA_RE.sub(r"\1", chunk)):
        try:
            return json.loads(attempt)
        except json.JSONDecodeError:
            continue
    return None


def _tags_from_object_regex(text: str) -> list[SuggestedTag]:
    out: list[SuggestedTag] = []
    seen: set[str] = set()
    for match in _TAG_OBJECT_RE.finditer(text):
        raw_tag = match.group("tag")
        tag = json.loads(f'"{raw_tag}"') if "\\" in raw_tag else raw_tag
        key = tag.casefold()
        if key in seen:
            continue
        seen.add(key)
        gps_raw = match.group("gps")
        from_gps = gps_raw is not None and gps_raw.lower() == "true"
        out.append(SuggestedTag(text=tag, from_gps_hint=from_gps))
    return out


def _tags_from_parsed_json(data: object) -> list[SuggestedTag]:
    if isinstance(data, list):
        out: list[SuggestedTag] = []
        for item in data:
            if isinstance(item, str):
                out.append(SuggestedTag(text=item))
            elif isinstance(item, dict) and "tag" in item:
                gps = bool(item.get("ort_aus_gps") or item.get("from_gps_hint"))
                out.append(SuggestedTag(text=str(item["tag"]), from_gps_hint=gps))
        return out
    if isinstance(data, dict) and "tags" in data:
        return _tags_from_parsed_json(data["tags"])
    return []