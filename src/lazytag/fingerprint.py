"""Dateifingerabdruck für Erkennung von Änderungen zwischen Vorschau und Übernahme."""

from __future__ import annotations

import hashlib
from pathlib import Path

_CHUNK_SIZE = 1024 * 1024


def file_fingerprint(path: Path) -> str:
    """SHA-256 über den Dateiinhalt (streaming, speicherschonend)."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()