"""Wiederherstellbare Sicherungen vor IPTC-Schreiben — niemals bestehende Backups überschreiben."""

from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path


def backup_path_for(root: Path, relative_file: str) -> Path:
    """
    Spiegel unter <wurzel>/.lazytag/backups/<relativ>.bak.<timestamp>
    Bei Kollision Zähler anhängen.
    """
    ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    rel = Path(relative_file)
    base = root / ".lazytag" / "backups" / rel.parent
    stem = rel.name
    candidate = base / f"{stem}.bak.{ts}"
    counter = 0
    while candidate.exists():
        counter += 1
        candidate = base / f"{stem}.bak.{ts}.{counter}"
    return candidate


def create_backup(source: Path, root: Path, relative_file: str) -> Path:
    dest = backup_path_for(root, relative_file)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
    return dest