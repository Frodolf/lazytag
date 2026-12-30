"""IPTC-IIM Keywords lesen und gezielt ergänzen (ExifTool)."""

from __future__ import annotations

import json
from pathlib import Path

from lazytag.subprocess_util import require_executable, run_checked

# IPTC-IIM Keyword-Länge in Bytes (Legacy); vor Schreiben prüfen.
MAX_KEYWORD_BYTES = 64


class IptcError(RuntimeError):
    """IPTC-Lesen/Schreiben oder Validierung fehlgeschlagen."""


def _exiftool() -> str:
    return require_executable("exiftool")


def read_iptc_keywords(path: Path) -> list[str]:
    """Vorhandene IPTC-IIM Keywords lesen; XMP wird nicht ausgewertet."""
    argv = [
        _exiftool(),
        "-charset",
        "iptc=UTF8",
        "-IPTC:Keywords",
        "-json",
        "-n",
        str(path),
    ]
    try:
        result = run_checked(argv, timeout_s=120.0)
    except FileNotFoundError:
        raise
    except Exception as exc:
        raise IptcError(f"ExifTool-Lesen fehlgeschlagen für {path}: {exc}") from exc

    data = json.loads(result.stdout or "[]")
    if not data:
        return []
    row = data[0]
    raw = row.get("Keywords")
    if raw is None:
        return []
    if isinstance(raw, str):
        return [raw]
    if isinstance(raw, list):
        return [str(x) for x in raw]
    return [str(raw)]


def keyword_byte_length(keyword: str, *, encoding: str = "utf-8") -> int:
    return len(keyword.encode(encoding))


def validate_new_keywords(existing: list[str], new_tags: list[str]) -> list[str]:
    """
    Nur noch nicht vorhandene Tags zurückgeben (Trim, case-insensitive).
    Jedes neue Keyword muss die Byte-Grenze einhalten.
    """
    norm_existing = {e.strip().casefold() for e in existing}

    accepted: list[str] = []
    for tag in new_tags:
        cleaned = tag.strip()
        if not cleaned:
            continue
        if cleaned.casefold() in norm_existing:
            continue
        if cleaned.casefold() in {a.casefold() for a in accepted}:
            continue
        if keyword_byte_length(cleaned) > MAX_KEYWORD_BYTES:
            raise IptcError(
                f"Keyword überschreitet {MAX_KEYWORD_BYTES} Bytes: {cleaned!r}"
            )
        accepted.append(cleaned)
        norm_existing.add(cleaned.casefold())
    return accepted


def append_iptc_keywords(path: Path, keywords: list[str]) -> None:
    """
    Keywords ergänzen ohne bestehende zu entfernen.
    ExifTool mit -overwrite_original_in_place reduziert Nebenwirkungen; Verhalten an Kopien prüfen.
    """
    if not keywords:
        return
    argv = [_exiftool(), "-charset", "iptc=UTF8", "-P", "-overwrite_original"]
    for kw in keywords:
        argv.append(f"-IPTC:Keywords+={kw}")
    argv.append(str(path))
    try:
        run_checked(argv, timeout_s=180.0)
    except Exception as exc:
        raise IptcError(f"ExifTool-Schreiben fehlgeschlagen für {path}: {exc}") from exc