"""JPEG-Dateien unter einem Verzeichnis finden."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

_JPEG_SUFFIXES = {".jpg", ".jpeg"}


def iter_jpeg_files(root: Path, *, follow_symlinks: bool = False) -> Iterator[Path]:
    """
    Alle JPEG-Dateien rekursiv unter root liefern.
    Standard: keine Symlinks folgen (Zyklen und Pfadausbruch vermeiden).
    """
    root = root.expanduser().resolve()
    if not root.is_dir():
        return

    for dirpath, dirnames, filenames in os.walk(root, followlinks=follow_symlinks):
        if not follow_symlinks:
            # Verzeichnis-Symlinks aus der weiteren Suche entfernen.
            dirnames[:] = [
                d for d in dirnames if not (Path(dirpath) / d).is_symlink()
            ]
        for name in filenames:
            path = Path(dirpath) / name
            if path.suffix.lower() not in _JPEG_SUFFIXES:
                continue
            if path.is_symlink() and not follow_symlinks:
                continue
            yield path