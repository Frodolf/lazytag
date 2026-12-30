"""Interaktive Prüfung mit Textual — Screen für Haupt-App oder eigenständiges review."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import ClassVar

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, Static

from lazytag.chafa import chafa_available, render_image
from lazytag.i18n import tr
from lazytag.paths import PathSecurityError
from lazytag.review_file import (
    BildEintrag,
    BildStatus,
    Pruefdatei,
    TagHerkunft,
    TagVorschlag,
    load_pruefdatei,
    resolve_bild_pfad,
    save_pruefdatei,
)
from lazytag.review_session import ReviewPrerequisiteError


def _review_bindings() -> list[Binding]:
    return [
        Binding("q", "leave_review", tr("review.binding.back"), show=True),
        Binding("s", "skip_image", tr("review.binding.skip"), show=True),
        Binding("c", "confirm_image", tr("review.binding.confirm"), show=True),
        Binding("space", "toggle_tag", tr("review.binding.toggle"), show=True),
        Binding("d", "delete_tag", tr("review.binding.delete"), show=True),
        Binding("a", "show_add", tr("review.binding.add"), show=True),
        Binding("escape", "hide_add", tr("review.binding.cancel"), show=False),
    ]


def apply_review_bindings() -> None:
    """Footer-Beschriftungen vor Anzeige des Review-Screens aktualisieren."""
    refresh_screen_bindings(ReviewScreen, _review_bindings())


def _tag_label(v: TagVorschlag) -> str:
    gps = tr("review.gps_marker") if v.herkunft == TagHerkunft.LLM_GPS else ""
    mark = "✓" if v.freigegeben else "○"
    return f"{mark}  {v.tag}{gps}"


class TagListItem(ListItem):
    def __init__(self, vorschlag: TagVorschlag) -> None:
        super().__init__(Label(_tag_label(vorschlag)))
        self.vorschlag = vorschlag

    def refresh_label(self) -> None:
        self.query_one(Label).update(_tag_label(self.vorschlag))


class ReviewScreen(Screen[None]):
    """Bild für Bild: Chafa oben, Tag-Liste unten."""

    CSS = """
    ReviewScreen {
        layout: vertical;
    }
    #image-panel {
        height: 1fr;
        min-height: 6;
        overflow: hidden;
    }
    #tags {
        height: 1fr;
        min-height: 5;
        border: solid $primary;
    }
    #add_tag {
        dock: bottom;
        display: none;
    }
    #add_tag.visible {
        display: block;
    }
    """

    BINDINGS: ClassVar[list[Binding]] = []

    def __init__(self, pruefdatei_path: Path) -> None:
        super().__init__()
        self._pruef_path = pruefdatei_path
        self._pruef: Pruefdatei = load_pruefdatei(pruefdatei_path)
        self._queue: list[int] = _pending_image_indices(self._pruef)
        self._queue_pos = 0
        self._eintrag: BildEintrag | None = None
        self._bild_path: Path | None = None
        self._image_index = -1

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical():
            yield Static("", id="meta")
            yield Static("", id="image-panel", markup=False)
            yield ListView(id="tags")
            yield Input(placeholder=tr("review.add_placeholder"), id="add_tag")
        yield Footer()

    def on_mount(self) -> None:
        if not self._queue:
            self.notify(tr("review.no_pending_images"), severity="warning")
            self._leave()
            return
        self._load_current()

    def _leave(self) -> None:
        self._persist()
        if len(self.app.screen_stack) > 1:
            self.app.pop_screen()
        else:
            self.app.exit()

    def _load_current(self) -> None:
        if self._queue_pos >= len(self._queue):
            self._persist()
            self.notify(tr("review.complete"))
            self._leave()
            return

        self._image_index = self._queue[self._queue_pos]
        self._eintrag = self._pruef.bilder[self._image_index]
        assert self._eintrag is not None

        try:
            self._bild_path = resolve_bild_pfad(self._pruef, self._eintrag)
        except PathSecurityError as exc:
            self.notify(str(exc), severity="error")
            self._queue_pos += 1
            self._load_current()
            return

        if not self._bild_path.is_file():
            self.notify(tr("review.file_missing", path=self._bild_path), severity="error")
            self._queue_pos += 1
            self._load_current()
            return

        total = len(self._pruef.bilder)
        self.query_one("#meta", Static).update(
            f"{self._eintrag.datei}  ({self._image_index + 1}/{total})"
        )
        self._render_image()
        self._reload_tag_list()
        self.query_one("#add_tag", Input).remove_class("visible")

    def _render_image(self) -> None:
        panel = self.query_one("#image-panel", Static)
        if self._bild_path is None:
            panel.update("")
            return
        cols, rows = shutil.get_terminal_size(fallback=(80, 24))
        image_rows = max(6, rows // 3)
        try:
            art = render_image(self._bild_path, columns=cols - 4, rows=image_rows)
            panel.update(Text.from_ansi(art))
        except (OSError, subprocess.CalledProcessError, FileNotFoundError) as exc:
            panel.update(tr("review.chafa_error", err=exc))

    def _reload_tag_list(self) -> None:
        tag_list = self.query_one("#tags", ListView)
        tag_list.clear()
        if self._eintrag is None:
            return
        if not self._eintrag.vorschlaege:
            tag_list.append(ListItem(Label(tr("review.no_suggestions"))))
            return
        for v in self._eintrag.vorschlaege:
            tag_list.append(TagListItem(v))
        if tag_list.children:
            tag_list.index = 0

    def _persist(self) -> None:
        save_pruefdatei(self._pruef_path, self._pruef)

    def _highlighted_tag_item(self) -> TagListItem | None:
        tag_list = self.query_one("#tags", ListView)
        child = tag_list.highlighted_child
        if isinstance(child, TagListItem):
            return child
        return None

    def action_toggle_tag(self) -> None:
        item = self._highlighted_tag_item()
        if item is None:
            return
        item.vorschlag.freigegeben = not item.vorschlag.freigegeben
        item.refresh_label()

    def action_delete_tag(self) -> None:
        if self._eintrag is None:
            return
        item = self._highlighted_tag_item()
        if item is None:
            return
        self._eintrag.vorschlaege.remove(item.vorschlag)
        self._reload_tag_list()

    def action_show_add(self) -> None:
        field = self.query_one("#add_tag", Input)
        field.add_class("visible")
        field.focus()

    def action_hide_add(self) -> None:
        field = self.query_one("#add_tag", Input)
        field.remove_class("visible")
        field.value = ""
        self.query_one("#tags", ListView).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "add_tag" or self._eintrag is None:
            return
        text = event.value.strip()
        if text:
            self._eintrag.vorschlaege.append(
                TagVorschlag(tag=text, freigegeben=True, herkunft=TagHerkunft.MANUELL)
            )
            self._reload_tag_list()
        event.input.value = ""
        self.action_hide_add()

    def action_confirm_image(self) -> None:
        if self._eintrag is None:
            return
        self._eintrag.geprueft = True
        self._persist()
        self._queue_pos += 1
        self._load_current()

    def action_skip_image(self) -> None:
        self._queue_pos += 1
        self._load_current()

    def action_leave_review(self) -> None:
        self._leave()


class ReviewTextualApp(App[None]):
    """Eigenständige App nur für ``lazytag review --ui textual``."""

    def __init__(self, pruefdatei_path: Path) -> None:
        super().__init__()
        self._pruef_path = pruefdatei_path

    def on_mount(self) -> None:
        self.push_screen(ReviewScreen(self._pruef_path))


def _pending_image_indices(pruef: Pruefdatei) -> list[int]:
    return [
        i
        for i, b in enumerate(pruef.bilder)
        if b.status == BildStatus.OK and not b.geprueft
    ]


def run_review_textual(pruefdatei_path: Path) -> None:
    apply_review_bindings()
    if not chafa_available():
        raise ReviewPrerequisiteError(tr("review.chafa_missing"))
    pruef = load_pruefdatei(pruefdatei_path)
    if not _pending_image_indices(pruef):
        print(tr("review.no_pending_hint1"), file=sys.stderr)
        print(tr("review.no_pending_hint2"), file=sys.stderr)
        return
    ReviewTextualApp(pruefdatei_path).run()