"""Sichere Pfadauflösung relativ zum Wurzelverzeichnis der Prüfdatei."""

from __future__ import annotations

import os
from pathlib import Path


class PathSecurityError(ValueError):
    """Pfad liegt außerhalb des Wurzels oder nutzt Symlinks zum Entkommen."""


def resolve_root(root: Path) -> Path:
    """Wurzel absolut und ohne nachfolgenden Schrägstrich."""
    return root.expanduser().resolve()


def resolve_under_root(root: Path, relative: str) -> Path:
    """
    relative Pfadangabe (POSIX aus der Prüfdatei) unter root auflösen.
    Kein '..', kein Ausbruch über realpath; Symlinks im Zielpfad werden nicht verfolgt
  (entspricht followlinks=False bei der Suche).
    """
    root_resolved = resolve_root(root)
    # Normalisieren ohne resolve(), damit Symlinks im Pfad nicht aufgelöst werden.
    parts = Path(relative.replace("\\", "/")).parts
    if relative.startswith("/") or ".." in parts:
        raise PathSecurityError(f"Ungültiger relativer Pfad: {relative!r}")

    candidate = root_resolved.joinpath(*parts)
    try:
        # commonpath wirft, wenn Laufwerke unterschiedlich (hier irrelevant auf Linux).
        common = os.path.commonpath([str(root_resolved), str(candidate)])
    except ValueError as exc:
        raise PathSecurityError(f"Pfad außerhalb des Wurzelverzeichnisses: {relative!r}") from exc

    if common != str(root_resolved):
        raise PathSecurityError(f"Pfad außerhalb des Wurzelverzeichnisses: {relative!r}")
    return candidate


def relative_posix_path(root: Path, file_path: Path) -> str:
    """Dateipfad relativ zu root als POSIX-String für die Prüfdatei."""
    root_resolved = resolve_root(root)
    resolved_file = file_path.expanduser().resolve()
    try:
        rel = resolved_file.relative_to(root_resolved)
    except ValueError as exc:
        raise PathSecurityError(f"Datei liegt nicht unter {root_resolved}: {file_path}") from exc
    return rel.as_posix()