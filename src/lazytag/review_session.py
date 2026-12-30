"""Interaktive Prüfung (review) — Chafa + bearbeitbare neue Tags, speichert nur die Prüfdatei."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from lazytag.chafa import chafa_available, render_image
from lazytag.config import configure_ui_locale
from lazytag.i18n import tr
from lazytag.paths import PathSecurityError
from lazytag.review_file import (
    BildEintrag,
    BildStatus,
    TagHerkunft,
    TagVorschlag,
    load_pruefdatei,
    resolve_bild_pfad,
    save_pruefdatei,
)


class ReviewPrerequisiteError(RuntimeError):
    pass


def _terminal_size() -> tuple[int, int]:
    try:
        size = shutil.get_terminal_size()
        return size.columns, size.lines
    except OSError:
        return 80, 24


def _print_tags(eintrag: BildEintrag) -> None:
    print(tr("review.new_tags_header"))
    if not eintrag.vorschlaege:
        print(f"  {tr('review.no_suggestions')}")
    for idx, v in enumerate(eintrag.vorschlaege, start=1):
        gps_mark = tr("review.gps_marker") if v.herkunft == TagHerkunft.LLM_GPS else ""
        flag = "✓" if v.freigegeben else " "
        print(f"  [{flag}] {idx}. {v.tag}{gps_mark}")


def _help() -> None:
    print(tr("review.help"))


def run_review(pruefdatei_path: Path, *, start_at: int = 0, ui: str = "classic") -> None:
    """
    Interaktive Prüfung. ui=classic (stdin) oder ui=textual (Textual).
    """
    configure_ui_locale()
    if ui == "textual":
        try:
            from lazytag.review_textual import run_review_textual
        except ImportError as exc:
            raise ReviewPrerequisiteError(tr("review.textual_missing")) from exc
        run_review_textual(pruefdatei_path)
        return
    if ui != "classic":
        raise ReviewPrerequisiteError(tr("review.unknown_ui", ui=ui))
    run_review_classic(pruefdatei_path, start_at=start_at)


def run_review_classic(pruefdatei_path: Path, *, start_at: int = 0) -> None:
    if not chafa_available():
        raise ReviewPrerequisiteError(tr("review.chafa_missing"))
    if not sys.stdin.isatty():
        raise ReviewPrerequisiteError(tr("review.no_tty"))

    pruef = load_pruefdatei(pruefdatei_path)
    cols, rows = _terminal_size()
    image_rows = max(8, rows // 2)

    for index in range(start_at, len(pruef.bilder)):
        eintrag = pruef.bilder[index]
        if eintrag.status != BildStatus.OK:
            continue
        if eintrag.geprueft:
            continue

        try:
            bild_pfad = resolve_bild_pfad(pruef, eintrag)
        except PathSecurityError as exc:
            print(tr("review.skip_file", file=eintrag.datei, reason=exc))
            continue
        if not bild_pfad.is_file():
            print(tr("review.file_missing", path=bild_pfad))
            continue

        while True:
            os.system("clear" if os.environ.get("TERM") else "")
            print(f"=== {eintrag.datei} ({index + 1}/{len(pruef.bilder)}) ===")
            try:
                art = render_image(bild_pfad, columns=cols - 2, rows=image_rows)
                print(art, end="" if art.endswith("\n") else "\n")
            except (OSError, subprocess.CalledProcessError, FileNotFoundError) as exc:
                print(tr("review.chafa_error", err=exc))
            _print_tags(eintrag)
            _help()
            cmd = input("> ").strip()

            if cmd == "?":
                continue
            if cmd in ("q", "quit"):
                save_pruefdatei(pruefdatei_path, pruef)
                return
            if cmd in ("s", "skip", ""):
                break
            if cmd in ("c", "confirm"):
                for v in eintrag.vorschlaege:
                    v.freigegeben = True
                eintrag.geprueft = True
                save_pruefdatei(pruefdatei_path, pruef)
                break
            if cmd == "+":
                text = input(f"{tr('review.new_tag_prompt')}: ").strip()
                if text:
                    eintrag.vorschlaege.append(
                        TagVorschlag(tag=text, freigegeben=True, herkunft=TagHerkunft.MANUELL)
                    )
                continue
            if cmd.isdigit():
                num = int(cmd)
                if 1 <= num <= len(eintrag.vorschlaege):
                    eintrag.vorschlaege.pop(num - 1)
                continue
            if cmd.startswith("+"):
                text = cmd[1:].strip()
                if text:
                    eintrag.vorschlaege.append(
                        TagVorschlag(tag=text, freigegeben=True, herkunft=TagHerkunft.MANUELL)
                    )
                continue
            if cmd.startswith("c"):
                # „c“ gefolgt von Nummern: nur diese freigeben
                parts = cmd.split()
                if len(parts) == 1:
                    # bereits oben
                    for v in eintrag.vorschlaege:
                        v.freigegeben = True
                else:
                    chosen = {int(p) for p in parts[1:] if p.isdigit()}
                    for i, v in enumerate(eintrag.vorschlaege, start=1):
                        v.freigegeben = i in chosen
                eintrag.geprueft = True
                save_pruefdatei(pruefdatei_path, pruef)
                break
            print(tr("review.unknown_cmd"))

        if eintrag.geprueft:
            save_pruefdatei(pruefdatei_path, pruef)

    save_pruefdatei(pruefdatei_path, pruef)