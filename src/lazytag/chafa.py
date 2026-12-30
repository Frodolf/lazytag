"""Chafa-Bildvorschau im Terminal (ohne Shell-Interpretation der Pfade)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from lazytag.subprocess_util import require_executable


def chafa_available() -> bool:
    return shutil.which("chafa") is not None


def render_image(path: Path, *, columns: int | None = None, rows: int | None = None) -> str:
    """
    Bild als ANSI-Ausgabe erzeugen. Pfad wird als argv-Argument übergeben, nie über die Shell.
    """
    argv = [require_executable("chafa"), "--symbols", "all"]
    if columns is not None:
        argv.extend(["--size", f"{max(columns, 20)}x{rows or 0}"])
    argv.append(str(path))
    result = subprocess.run(argv, check=True, capture_output=True, text=True)
    return result.stdout