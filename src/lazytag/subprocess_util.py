"""Subprocess-Helfer — niemals shell=True (Chafa, ExifTool)."""

from __future__ import annotations

import shutil
import subprocess


def require_executable(name: str) -> str:
    """Vollständigen Pfad eines Pflichtprogramms oder aussagekräftigen Fehler."""
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(
            f"Pflichtprogramm {name!r} nicht gefunden (PATH). "
            f"Bitte installieren und erneut versuchen."
        )
    return found


def run_checked(argv: list[str], *, timeout_s: float | None = None) -> subprocess.CompletedProcess[str]:
    """Subprocess mit Text-Ausgabe; bei Fehler CalledProcessError."""
    return subprocess.run(
        argv,
        check=True,
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )