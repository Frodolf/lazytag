"""CLI-Einstieg (Typer): Default → TUI, Unterbefehle preview/review/apply."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer

from lazytag.apply import run_apply
from lazytag.config import configure_ui_locale, load_settings
from lazytag.i18n import parse_lang_flag, tr
from lazytag.preview import run_preview
from lazytag.review_session import ReviewPrerequisiteError, run_review
from lazytag.tui import run_tui

# UI-Texte für Typer-Hilfen: Konfiguration/Umgebung bereits beim Start lesen.
configure_ui_locale()

app = typer.Typer(
    name="lazytag",
    no_args_is_help=False,
    add_completion=False,
    help=tr("cli.help"),
)


_SUBCOMMANDS = frozenset({"preview", "review", "apply"})


@app.callback()
def app_callback(
    lang: Annotated[
        str | None,
        typer.Option("--lang", help=tr("cli.lang"), metavar="de|en"),
    ] = None,
) -> None:
    configure_ui_locale(override=lang)


@app.command("preview")
def preview_cmd(
    path: Annotated[
        Path | None,
        typer.Argument(help=tr("cli.preview.root")),
    ] = None,
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help=tr("cli.preview.output")),
    ] = Path("vorschlaege.json"),
    force: Annotated[
        bool,
        typer.Option("--force", help=tr("cli.preview.force")),
    ] = False,
    no_merge: Annotated[
        bool,
        typer.Option("--no-merge", help=tr("cli.preview.no_merge")),
    ] = False,
) -> None:
    root = path or Path.cwd()
    settings = load_settings()
    try:
        run_preview(
            root,
            output,
            settings=settings,
            force=force,
            merge_existing=not no_merge,
            on_progress=lambda msg: typer.echo(msg, err=True),
        )
    except FileExistsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    typer.echo(tr("cli.preview.written", path=output))


@app.command("review")
def review_cmd(
    pruefdatei: Annotated[
        Path,
        typer.Argument(help=tr("cli.review.file")),
    ],
    ui: Annotated[
        str,
        typer.Option("--ui", help=tr("cli.review.ui")),
    ] = "classic",
) -> None:
    try:
        run_review(pruefdatei, ui=ui)
    except ReviewPrerequisiteError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc


@app.command("apply")
def apply_cmd(
    pruefdatei: Annotated[Path, typer.Argument(help=tr("cli.apply.file"))],
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help=tr("cli.apply.dry_run")),
    ] = False,
) -> None:
    results = run_apply(pruefdatei, dry_run=dry_run)
    exit_code = 0
    for line in results:
        typer.echo(f"{line.datei}: {line.message}")
        if not line.ok:
            exit_code = 1
    if exit_code:
        raise typer.Exit(exit_code)


def main() -> None:
    """
    Typer verträgt kein optionales Positional-Argument auf dem Callback neben Unterbefehlen.
    Deshalb: ``lazytag`` / ``lazytag /pfad`` vor dem Typer-Router für die TUI.
    """
    argv = list(sys.argv[1:])
    argv, lang = parse_lang_flag(argv)
    configure_ui_locale(override=lang)
    if argv and argv[0] in _SUBCOMMANDS:
        sys.argv = [sys.argv[0], *argv]
        app()
        return
    if not argv:
        raise SystemExit(run_tui(None))
    if len(argv) == 1 and not argv[0].startswith("-"):
        raise SystemExit(run_tui(Path(argv[0])))
    sys.argv = [sys.argv[0], *argv]
    app()


if __name__ == "__main__":
    main()