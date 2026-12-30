"""Textual-Hauptoberfläche — regulärer Einstieg: nur ``lazytag`` ausführen."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, RichLog, Static

from lazytag.apply import run_apply
from lazytag.config import PathSettings, configure_ui_locale, load_path_settings, load_settings
from lazytag.i18n import tr
from lazytag.preview import run_preview
from lazytag.review_textual import ReviewScreen, apply_review_bindings
from lazytag.textual_bindings import refresh_screen_bindings


def _main_menu_bindings() -> list[Binding]:
    return [
        Binding("1", "edit_foto", tr("textual.binding.directory"), show=True),
        Binding("2", "edit_pruef", tr("textual.binding.review_file"), show=True),
        Binding("3", "run_preview", tr("textual.binding.preview"), show=True),
        Binding("4", "run_review", tr("textual.binding.review"), show=True),
        Binding("5", "run_apply_dry", tr("textual.binding.dry_run"), show=True),
        Binding("6", "run_apply", tr("textual.binding.apply"), show=True),
        Binding("q", "request_quit", tr("textual.binding.quit"), show=True),
        Binding("escape", "hide_path_edit", show=False),
    ]


def apply_main_menu_bindings() -> None:
    refresh_screen_bindings(MainMenuScreen, _main_menu_bindings())


class MainMenuScreen(Screen[None]):
    """
    Hauptmenü als Screen — Footer-Tasten gehören zum Screen, nicht zur App.
    So bleiben sie sichtbar, ohne dass zuerst Tab (Fokuswechsel) nötig ist.
    """

    CSS = """
    #log {
        height: 1fr;
        border: solid $primary;
        min-height: 8;
    }
    #path-edit {
        display: none;
    }
    #path-edit.visible {
        display: block;
    }
    """

    # Wird in apply_main_menu_bindings() nach configure_ui_locale() gesetzt.
    BINDINGS: ClassVar[list[Binding]] = []

    def __init__(self, paths: PathSettings) -> None:
        super().__init__()
        self._paths = paths
        self._edit_target: str | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical():
            yield Static("", id="summary")
            yield Input(
                placeholder=tr("textual.path.placeholder"),
                id="path-edit",
                disabled=True,
            )
            # Kein Tastaturfokus — sonst bleibt der Footer oft leer, bis Tab gedrückt wird.
            yield RichLog(id="log", highlight=True, markup=True)
        yield Footer()

    def on_mount(self) -> None:
        # RichLog akzeptiert kein can_focus= im Konstruktor — Property nach dem Mount setzen.
        self.query_one("#log", RichLog).can_focus = False
        self._refresh_summary()
        self.query_one("#log", RichLog).write(tr("textual.welcome"))

    def _refresh_summary(self) -> None:
        self.query_one("#summary", Static).update(
            f"{tr('textual.summary.photos')}:  {self._paths.foto_verzeichnis}\n"
            f"{tr('textual.summary.review_file')}: {self._paths.pruefdatei}"
        )

    def _log(self) -> RichLog:
        return self.query_one("#log", RichLog)

    def _write_log(self, message: str) -> None:
        """Nur vom UI-Thread aufrufen (z. B. via app.call_from_thread)."""
        self._log().write(message)

    def _notify_from_ui(self, message: str, *, severity: str = "information") -> None:
        self.notify(message, severity=severity)

    def action_request_quit(self) -> None:
        self.app.exit()

    def action_edit_foto(self) -> None:
        self._begin_path_edit("foto")

    def action_edit_pruef(self) -> None:
        self._begin_path_edit("pruef")

    def _begin_path_edit(self, target: str) -> None:
        self._edit_target = target
        field = self.query_one("#path-edit", Input)
        current = (
            str(self._paths.foto_verzeichnis)
            if target == "foto"
            else str(self._paths.pruefdatei)
        )
        field.value = current
        field.disabled = False
        field.add_class("visible")
        field.focus()

    def action_hide_path_edit(self) -> None:
        field = self.query_one("#path-edit", Input)
        field.remove_class("visible")
        field.disabled = True
        field.blur()
        self._edit_target = None

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "path-edit" or not self._edit_target:
            return
        text = event.value.strip()
        if text:
            path = Path(text).expanduser()
            if self._edit_target == "foto":
                self._paths = replace(self._paths, foto_verzeichnis=path)
            else:
                self._paths = replace(self._paths, pruefdatei=path)
            self._refresh_summary()
            self._log().write(tr("textual.path.set", path=path))
        self.action_hide_path_edit()

    def action_run_preview(self) -> None:
        self.run_worker(self._worker_preview, thread=True, exclusive=True)

    def _worker_preview(self) -> None:
        settings = load_settings()
        try:

            app = self.app

            def on_progress(msg: str) -> None:
                app.call_from_thread(self._write_log, msg)

            run_preview(
                self._paths.foto_verzeichnis,
                self._paths.pruefdatei,
                settings=settings,
                merge_existing=True,
                on_progress=on_progress,
            )
            app.call_from_thread(
                self._notify_from_ui,
                tr("textual.preview.done", path=self._paths.pruefdatei),
            )
        except (OSError, FileExistsError, ValueError) as exc:
            self.app.call_from_thread(
                self._notify_from_ui, str(exc), severity="error"
            )

    def action_run_review(self) -> None:
        if not self._paths.pruefdatei.is_file():
            self.notify(tr("textual.review.missing_file"), severity="warning")
            return
        apply_review_bindings()
        self.app.push_screen(ReviewScreen(self._paths.pruefdatei))

    def action_run_apply_dry(self) -> None:
        self.run_worker(lambda: self._worker_apply(dry_run=True), thread=True, exclusive=True)

    def action_run_apply(self) -> None:
        self.notify(tr("textual.apply.start"), severity="information")
        self.run_worker(lambda: self._worker_apply(dry_run=False), thread=True, exclusive=True)

    def _worker_apply(self, *, dry_run: bool) -> None:
        app = self.app
        if not self._paths.pruefdatei.is_file():
            app.call_from_thread(
                self._notify_from_ui, tr("textual.apply.missing_file"), severity="error"
            )
            return
        for line in run_apply(self._paths.pruefdatei, dry_run=dry_run):
            app.call_from_thread(
                self._write_log, f"{line.datei}: {line.message}"
            )


class MainTextualApp(App[None]):
    """Shell — zeigt nur den Hauptmenü-Screen."""

    def __init__(self, paths: PathSettings) -> None:
        super().__init__()
        self._paths = paths

    def on_mount(self) -> None:
        self.push_screen(MainMenuScreen(self._paths))


def run_main_textual(initial_foto: Path | None = None) -> int:
    configure_ui_locale()
    apply_main_menu_bindings()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print(tr("tui.need_tty"), file=sys.stderr)
        return 1
    paths = load_path_settings(initial_foto=initial_foto)
    MainTextualApp(paths).run()
    return 0