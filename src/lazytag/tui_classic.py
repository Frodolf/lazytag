"""Klassisches Text-Menü (Fallback ohne Textual oder ui.main = classic)."""

from __future__ import annotations

import sys
from pathlib import Path

from lazytag.apply import run_apply
from lazytag.config import load_path_settings, load_settings
from lazytag.i18n import is_affirmative, tr
from lazytag.preview import run_preview
from lazytag.review_session import ReviewPrerequisiteError, run_review


def run_tui_classic(initial_root: Path | None = None) -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print(tr("tui.need_tty_stdio"), file=sys.stderr)
        return 1

    paths = load_path_settings(initial_foto=initial_root)
    root = paths.foto_verzeichnis
    pruef = paths.pruefdatei

    while True:
        print(f"\n{tr('tui.menu.title')}")
        print(f"{tr('tui.menu.directory')}: {root}")
        print(f"{tr('tui.menu.review_file')}:   {pruef}")
        print(
            f"\n{tr('tui.menu.option1')}\n"
            f"{tr('tui.menu.option2')}\n"
            f"{tr('tui.menu.option3')}\n"
            f"{tr('tui.menu.option4')}\n"
            f"{tr('tui.menu.option5')}\n"
            f"{tr('tui.menu.option6')}\n"
            f"{tr('tui.menu.quit')}"
        )
        try:
            choice = input(f"\n{tr('tui.menu.prompt')}: ").strip().lower()
        except EOFError:
            print(tr("tui.menu.eof"), file=sys.stderr)
            return 0

        if choice in ("q", "quit", "exit"):
            return 0
        if choice == "1":
            text = input(f"{tr('tui.prompt.new_root')}: ").strip()
            if text:
                root = Path(text).expanduser()
            continue
        if choice == "2":
            text = input(f"{tr('tui.prompt.new_review')}: ").strip()
            if text:
                pruef = Path(text).expanduser()
            continue
        if choice == "3":
            settings = load_settings()
            try:
                run_preview(root, pruef, settings=settings, merge_existing=True)
                print(tr("tui.preview.written", path=pruef))
            except (OSError, FileExistsError, ValueError) as exc:
                print(tr("tui.error", msg=exc), file=sys.stderr)
            continue
        if choice == "4":
            try:
                run_review(pruef, ui="textual")
            except ReviewPrerequisiteError as exc:
                print(exc, file=sys.stderr)
            except OSError as exc:
                print(tr("tui.error", msg=exc), file=sys.stderr)
            continue
        if choice == "5":
            for line in run_apply(pruef, dry_run=True):
                print(f"{line.datei}: {line.message}")
            continue
        if choice == "6":
            answer = input(tr("tui.apply.confirm")).strip().lower()
            if not is_affirmative(answer):
                continue
            for line in run_apply(pruef, dry_run=False):
                print(f"{line.datei}: {line.message}")
            continue
        print(tr("tui.menu.unknown"))