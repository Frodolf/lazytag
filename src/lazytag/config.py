"""Zentrale Einstellungen: Defaults → TOML-Datei(en) → Umgebungsvariablen."""

from __future__ import annotations

import os
import tomllib
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lazytag.i18n import infer_language_from_env, normalize_language

# ``--lang`` / Typer-Callback — bleibt für den Prozess, auch wenn später
# configure_ui_locale() ohne Argument aufgerufen wird (TUI-Einstieg).
_cli_language_override: ContextVar[str | None] = ContextVar(
    "cli_language_override",
    default=None,
)


@dataclass(frozen=True, slots=True)
class LanguageSettings:
    """UI und Tag-Sprache — getrennt konfigurierbar."""

    ui: str = "de"
    tag: str = "de"


@dataclass(frozen=True, slots=True)
class Settings:
    """Laufzeitkonfiguration — bewusst ohne Netzwerk-Defaults außerhalb localhost."""

    provider: str = "strata"
    strata_base_url: str = "http://127.0.0.1:8080/v1"
    strata_model: str = "qwen4-35b-a3b-ud-iq3_xxs"
    request_timeout_s: float = 120.0
    max_tags_per_image: int = 10
    tag_language: str = "de"


@dataclass(frozen=True, slots=True)
class UiSettings:
    """Welche Hauptoberfläche ``lazytag`` ohne Unterbefehl startet."""

    main: str = "textual"  # textual | classic


@dataclass(frozen=True, slots=True)
class PathSettings:
    """Standardpfade für die TUI — überschreibbar per TOML und beim Lauf."""

    foto_verzeichnis: Path
    pruefdatei: Path


def _xdg_config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")).expanduser()


def config_file_candidates(cwd: Path | None = None) -> list[Path]:
    base = (cwd or Path.cwd()).expanduser()
    files = [
        _xdg_config_home() / "lazytag" / "config.toml",
        base / "lazytag.toml",
    ]
    explicit = os.environ.get("LAZYTAG_CONFIG")
    if explicit:
        files.append(Path(explicit).expanduser())
    return files


def _load_toml_file(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except OSError:
        return {}
    return data if isinstance(data, dict) else {}


def _merged_toml_root(cwd: Path | None = None) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for path in config_file_candidates(cwd):
        if not path.is_file():
            continue
        data = _load_toml_file(path)
        for key, value in data.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                merged[key] = {**merged[key], **value}
            else:
                merged[key] = value
    return merged


def _merged_toml_layer(cwd: Path | None = None) -> dict[str, Any]:
    section = _merged_toml_root(cwd).get("analysis")
    return section if isinstance(section, dict) else {}


def _default_language(cwd: Path | None = None) -> str:
    """Gemeinsame Basis: LAZYTAG_LANGUAGE, dann TOML [locale], dann $LANG."""
    if os.environ.get("LAZYTAG_LANGUAGE"):
        return normalize_language(os.environ["LAZYTAG_LANGUAGE"])
    root = _merged_toml_root(cwd)
    locale = root.get("locale")
    if isinstance(locale, dict) and locale.get("language"):
        return normalize_language(str(locale["language"]))
    return infer_language_from_env()


def load_language_settings(*, cwd: Path | None = None) -> LanguageSettings:
    default = _default_language(cwd)
    root = _merged_toml_root(cwd)
    ui_layer = root.get("ui")
    analysis_layer = _merged_toml_layer(cwd)
    cli = _cli_language_override.get()

    ui = default
    tag = default
    if isinstance(ui_layer, dict) and ui_layer.get("language"):
        ui = normalize_language(str(ui_layer["language"]))
    if isinstance(analysis_layer, dict) and analysis_layer.get("tag_language"):
        tag = normalize_language(str(analysis_layer["tag_language"]))

    if cli is not None:
        ui = cli
        if not os.environ.get("LAZYTAG_TAG_LANGUAGE") and not (
            isinstance(analysis_layer, dict) and analysis_layer.get("tag_language")
        ):
            tag = cli

    ui = normalize_language(os.environ.get("LAZYTAG_UI_LANGUAGE", ui))
    tag = normalize_language(os.environ.get("LAZYTAG_TAG_LANGUAGE", tag))
    return LanguageSettings(ui=ui, tag=tag)


def configure_ui_locale(*, cwd: Path | None = None, override: str | None = None) -> str:
    """UI-Sprachkontext setzen (i18n) — vor TUI/CLI-Ausgabe aufrufen."""
    from lazytag.i18n import set_ui_language

    if override is not None:
        _cli_language_override.set(normalize_language(override))

    langs = load_language_settings(cwd=cwd)
    set_ui_language(langs.ui)
    return langs.ui


def load_settings(*, cwd: Path | None = None) -> Settings:
    defaults = Settings()
    layer = _merged_toml_layer(cwd)
    current = Settings(
        provider=str(layer.get("provider", defaults.provider)),
        strata_base_url=str(
            layer.get("base_url") or layer.get("strata_base_url") or defaults.strata_base_url
        ).rstrip("/"),
        strata_model=str(
            layer.get("model") or layer.get("strata_model") or defaults.strata_model
        ),
        request_timeout_s=float(layer.get("request_timeout_s", defaults.request_timeout_s)),
        max_tags_per_image=int(
            layer.get("max_tags") or layer.get("max_tags_per_image") or defaults.max_tags_per_image
        ),
    )

    provider = os.environ.get("LAZYTAG_PROVIDER", current.provider)
    base = os.environ.get("LAZYTAG_STRATA_BASE_URL", current.strata_base_url)
    model = os.environ.get("LAZYTAG_STRATA_MODEL", current.strata_model)
    timeout = float(os.environ.get("LAZYTAG_REQUEST_TIMEOUT_S", current.request_timeout_s))
    max_tags = int(os.environ.get("LAZYTAG_MAX_TAGS", current.max_tags_per_image))
    langs = load_language_settings(cwd=cwd)
    return Settings(
        provider=provider,
        strata_base_url=base.rstrip("/"),
        strata_model=model,
        request_timeout_s=timeout,
        max_tags_per_image=max_tags,
        tag_language=langs.tag,
    )


def load_ui_settings(*, cwd: Path | None = None) -> UiSettings:
    root = _merged_toml_root(cwd)
    ui = root.get("ui")
    main = "textual"
    if isinstance(ui, dict) and ui.get("main") is not None:
        main = str(ui["main"])
    main = os.environ.get("LAZYTAG_UI", main)
    return UiSettings(main=main)


def load_path_settings(
    *,
    cwd: Path | None = None,
    initial_foto: Path | None = None,
) -> PathSettings:
    """Pfade für ``lazytag`` ohne Argumente — CLI-Argument schlägt TOML."""
    work = (cwd or Path.cwd()).expanduser()
    root_cfg = _merged_toml_root(work)
    paths = root_cfg.get("paths")
    foto = work
    pruef = work / "vorschlaege.json"
    if isinstance(paths, dict):
        if paths.get("foto_verzeichnis"):
            foto = Path(str(paths["foto_verzeichnis"])).expanduser()
        if paths.get("pruefdatei"):
            pruef = Path(str(paths["pruefdatei"])).expanduser()
    if initial_foto is not None:
        foto = initial_foto.expanduser()
    return PathSettings(foto_verzeichnis=foto, pruefdatei=pruef)