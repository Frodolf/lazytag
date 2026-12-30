"""Textual-Tasten: dynamische BINDINGS nach i18n setzen."""

from __future__ import annotations

from typing import TypeVar

from textual.binding import Binding
from textual.screen import Screen

_ScreenT = TypeVar("_ScreenT", bound=type[Screen])


def refresh_screen_bindings(screen_cls: _ScreenT, bindings: list[Binding]) -> _ScreenT:
    """
    Textual merged ``BINDINGS`` beim Klassen-Import in ``_merged_bindings``.
    Übersetzte Footer-Labels daher vor dem ersten Screen-Mount neu aufbauen.
    """
    screen_cls.BINDINGS = bindings
    screen_cls._merged_bindings = screen_cls._merge_bindings()
    return screen_cls