"""Einfache Fortschrittsmeldungen für lange Läufe (stderr, TTY)."""

from __future__ import annotations

import sys
from collections.abc import Callable

ProgressFn = Callable[[str], None] | None


def stderr_progress(message: str) -> None:
    if sys.stderr.isatty():
        print(message, file=sys.stderr, flush=True)