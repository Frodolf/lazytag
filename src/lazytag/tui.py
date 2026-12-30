"""Regulärer Einstieg ohne Unterbefehl — Textual (Standard) oder klassisches Menü."""

from __future__ import annotations

import sys
from pathlib import Path

from lazytag.config import configure_ui_locale, load_ui_settings
from lazytag.i18n import tr
from lazytag.tui_classic import run_tui_classic


def run_tui(initial_root: Path | None = None) -> int:
    configure_ui_locale()
    ui = load_ui_settings()
    if ui.main == "textual":
        try:
            from lazytag.main_textual import run_main_textual

            return run_main_textual(initial_foto=initial_root)
        except ImportError:
            print(tr("tui.textual_missing"), file=sys.stderr)
            return run_tui_classic(initial_root)
    return run_tui_classic(initial_root)