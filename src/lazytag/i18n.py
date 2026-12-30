"""UI-Sprache (de/en) — zentrale Texte, keine Abhängigkeit von gettext."""

from __future__ import annotations

import os
import re
from contextvars import ContextVar

_SUPPORTED = frozenset({"de", "en"})

_ui_language: ContextVar[str] = ContextVar("ui_language", default="de")


def normalize_language(code: str | None) -> str:
    """de|en aus Kurzcode, Locale (en_US) oder None — sonst de."""
    if not code:
        return "de"
    raw = code.strip().lower().replace("_", "-")
    if raw in _SUPPORTED:
        return raw
    if raw.startswith("en"):
        return "en"
    if raw.startswith("de"):
        return "de"
    return "de"


def infer_language_from_env() -> str:
    """$LANG / $LC_ALL als Fallback, wenn nichts in lazytag konfiguriert ist."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(var)
        if val and val.lower() not in ("c", "posix"):
            return normalize_language(val.split(".", 1)[0])
    return "de"


def set_ui_language(lang: str) -> None:
    _ui_language.set(normalize_language(lang))


def get_ui_language() -> str:
    return _ui_language.get()


def tr(key: str, /, **kwargs: object) -> str:
    """Übersetzter UI-Text für den aktiven Sprachkontext."""
    lang = get_ui_language()
    table = _MESSAGES.get(key)
    if table is None:
        text = key
    else:
        text = table.get(lang) or table["de"]
    if kwargs:
        return text.format(**kwargs)
    return text


def parse_lang_flag(argv: list[str]) -> tuple[list[str], str | None]:
    """
    ``--lang de|en`` aus argv entfernen (für TUI-Einstieg ohne Typer-Callback).
    """
    out: list[str] = []
    lang: str | None = None
    i = 0
    while i < len(argv):
        token = argv[i]
        if token == "--lang" and i + 1 < len(argv):
            lang = argv[i + 1]
            i += 2
            continue
        if token.startswith("--lang="):
            lang = token.split("=", 1)[1]
            i += 1
            continue
        out.append(token)
        i += 1
    return out, lang


# Kurzschlüssel → {de, en}
_MESSAGES: dict[str, dict[str, str]] = {
    "cli.help": {
        "de": "Lokale JPEG-Verschlagwortung (IPTC) mit konfigurierbarem Analysedienst.",
        "en": "Local JPEG keywording (IPTC) with a configurable analysis service.",
    },
    "cli.preview.root": {
        "de": "Wurzelverzeichnis mit JPEGs",
        "en": "Root directory of JPEGs",
    },
    "cli.preview.output": {
        "de": "Prüfdatei (JSON)",
        "en": "Review file (JSON)",
    },
    "cli.preview.force": {
        "de": "Bestehende Ausgabedatei ohne Rückfrage überschreiben",
        "en": "Overwrite existing output without prompting",
    },
    "cli.preview.no_merge": {
        "de": "Keine Wiederverwendung bestehender Analyse aus der Ausgabedatei",
        "en": "Do not reuse prior analysis from the output file",
    },
    "cli.preview.written": {
        "de": "Prüfdatei geschrieben: {path}",
        "en": "Review file written: {path}",
    },
    "cli.review.file": {
        "de": "Prüfdatei aus preview",
        "en": "Review file from preview",
    },
    "cli.review.ui": {
        "de": "Oberfläche: classic (Eingabezeile) oder textual (Textual)",
        "en": "Interface: classic (line input) or textual (Textual)",
    },
    "cli.apply.file": {
        "de": "Prüfdatei mit Freigaben",
        "en": "Review file with approvals",
    },
    "cli.apply.dry_run": {
        "de": "Nur geplante Änderungen anzeigen",
        "en": "Show planned changes only",
    },
    "cli.lang": {
        "de": "Oberflächensprache: de oder en",
        "en": "UI language: de or en",
    },
    "tui.need_tty": {
        "de": "lazytag benötigt ein interaktives Terminal.",
        "en": "lazytag requires an interactive terminal.",
    },
    "tui.need_tty_stdio": {
        "de": "lazytag benötigt ein interaktives Terminal (stdin/stdout).",
        "en": "lazytag requires an interactive terminal (stdin/stdout).",
    },
    "tui.textual_missing": {
        "de": "Textual fehlt — bitte installieren: pip install -e .",
        "en": "Textual is missing — install with: pip install -e .",
    },
    "tui.menu.title": {"de": "=== lazytag ===", "en": "=== lazytag ==="},
    "tui.menu.directory": {"de": "Verzeichnis", "en": "Directory"},
    "tui.menu.review_file": {"de": "Prüfdatei", "en": "Review file"},
    "tui.menu.option1": {
        "de": "1) Verzeichnis ändern",
        "en": "1) Change directory",
    },
    "tui.menu.option2": {
        "de": "2) Prüfdatei ändern",
        "en": "2) Change review file",
    },
    "tui.menu.option3": {
        "de": "3) Vorschau (preview)",
        "en": "3) Preview",
    },
    "tui.menu.option4": {
        "de": "4) Prüfen (review)",
        "en": "4) Review",
    },
    "tui.menu.option5": {
        "de": "5) Übernahme Trockenlauf (apply --dry-run)",
        "en": "5) Apply dry-run",
    },
    "tui.menu.option6": {
        "de": "6) Übernahme (apply) — schreibt IPTC",
        "en": "6) Apply — writes IPTC",
    },
    "tui.menu.quit": {"de": "q) Beenden", "en": "q) Quit"},
    "tui.menu.prompt": {"de": "Auswahl", "en": "Choice"},
    "tui.menu.unknown": {"de": "Unbekannte Auswahl.", "en": "Unknown choice."},
    "tui.menu.eof": {"de": "Eingabe beendet.", "en": "Input ended."},
    "tui.prompt.new_root": {
        "de": "Neues Wurzelverzeichnis",
        "en": "New root directory",
    },
    "tui.prompt.new_review": {
        "de": "Neue Prüfdatei",
        "en": "New review file",
    },
    "tui.preview.written": {
        "de": "Vorschau geschrieben: {path}",
        "en": "Preview written: {path}",
    },
    "tui.error": {"de": "Fehler: {msg}", "en": "Error: {msg}"},
    "tui.apply.confirm": {
        "de": "Übernahme schreibt IPTC in die Originale (nach Backup). Fortfahren? [y/N] ",
        "en": "Apply writes IPTC to originals (after backup). Continue? [y/N] ",
    },
    "textual.welcome": {
        "de": "Willkommen — Aktionen über die Zifferntasten unten in der Leiste.",
        "en": "Welcome — use the number keys in the footer bar.",
    },
    "textual.summary.photos": {"de": "Fotos", "en": "Photos"},
    "textual.summary.review_file": {"de": "Prüfdatei", "en": "Review file"},
    "textual.path.placeholder": {
        "de": "Neuer Pfad, Enter …",
        "en": "New path, Enter …",
    },
    "textual.path.set": {"de": "Pfad gesetzt: {path}", "en": "Path set: {path}"},
    "textual.binding.directory": {"de": "Verzeichnis", "en": "Directory"},
    "textual.binding.review_file": {"de": "Prüfdatei", "en": "Review file"},
    "textual.binding.preview": {"de": "Vorschau", "en": "Preview"},
    "textual.binding.review": {"de": "Prüfen", "en": "Review"},
    "textual.binding.dry_run": {"de": "Trockenlauf", "en": "Dry run"},
    "textual.binding.apply": {"de": "Übernahme", "en": "Apply"},
    "textual.binding.quit": {"de": "Beenden", "en": "Quit"},
    "textual.preview.done": {
        "de": "Vorschau geschrieben: {path}",
        "en": "Preview written: {path}",
    },
    "textual.review.missing_file": {
        "de": "Prüfdatei fehlt — zuerst Vorschau (3).",
        "en": "Review file missing — run Preview first (3).",
    },
    "textual.apply.start": {
        "de": "Übernahme startet — Backup unter .lazytag/backups/",
        "en": "Apply starting — backups under .lazytag/backups/",
    },
    "textual.apply.missing_file": {
        "de": "Prüfdatei fehlt.",
        "en": "Review file missing.",
    },
    "review.chafa_missing": {
        "de": "Chafa ist nicht installiert. Interaktive Prüfung nicht möglich (keine Bildänderung).",
        "en": "Chafa is not installed. Interactive review is not possible (no image changes).",
    },
    "review.no_tty": {
        "de": "Kein interaktives Terminal — review benötigt eine TTY.",
        "en": "Not a TTY — review requires an interactive terminal.",
    },
    "review.textual_missing": {
        "de": 'Textual-Oberfläche nicht verfügbar — installieren: pip install -e "."',
        "en": 'Textual UI not available — install with: pip install -e "."',
    },
    "review.unknown_ui": {
        "de": "Unbekannte Oberfläche: {ui!r} (classic|textual)",
        "en": "Unknown interface: {ui!r} (classic|textual)",
    },
    "review.new_tags_header": {
        "de": "Neue Tags (nur Vorschläge — vorhandene IPTC-Tags bleiben unverändert):",
        "en": "New tags (suggestions only — existing IPTC tags are unchanged):",
    },
    "review.no_suggestions": {
        "de": "(keine Vorschläge)",
        "en": "(no suggestions)",
    },
    "review.help": {
        "de": (
            "\nTasten: Nummer+Enter entfernen | +Enter Tag hinzufügen | c Bestätigen | "
            "s Überspringen | q Beenden | ? Hilfe\n"
        ),
        "en": (
            "\nKeys: number+Enter remove | +Enter add tag | c Confirm | "
            "s Skip | q Quit | ? Help\n"
        ),
    },
    "review.skip_file": {
        "de": "Überspringe {file}: {reason}",
        "en": "Skipping {file}: {reason}",
    },
    "review.file_missing": {
        "de": "Datei fehlt: {path}",
        "en": "File missing: {path}",
    },
    "review.chafa_error": {
        "de": "(Chafa-Fehler: {err})",
        "en": "(Chafa error: {err})",
    },
    "review.new_tag_prompt": {"de": "Neuer Tag", "en": "New tag"},
    "review.unknown_cmd": {"de": "Unbekanntes Kommando.", "en": "Unknown command."},
    "review.gps_marker": {"de": " [LLM/GPS]", "en": " [LLM/GPS]"},
    "review.binding.back": {"de": "Zurück", "en": "Back"},
    "review.binding.skip": {"de": "Überspringen", "en": "Skip"},
    "review.binding.confirm": {"de": "Bestätigen", "en": "Confirm"},
    "review.binding.toggle": {"de": "Freigabe", "en": "Toggle"},
    "review.binding.delete": {"de": "Löschen", "en": "Delete"},
    "review.binding.add": {"de": "Tag hinzu", "en": "Add tag"},
    "review.binding.cancel": {"de": "Abbrechen", "en": "Cancel"},
    "review.add_placeholder": {
        "de": "Neuen Tag eingeben, Enter bestätigen …",
        "en": "Enter new tag, confirm with Enter …",
    },
    "review.no_pending_images": {
        "de": "Keine ungeprüften Bilder.",
        "en": "No unreviewed images.",
    },
    "review.complete": {
        "de": "Prüfung abgeschlossen.",
        "en": "Review complete.",
    },
    "review.no_pending_hint1": {
        "de": "Keine ungeprüften Bilder in der Prüfdatei (alle bereits geprüft oder kein Status „ok“).",
        "en": 'No unreviewed images in the review file (all reviewed or status not "ok").',
    },
    "review.no_pending_hint2": {
        "de": "Neue Vorschau mit „lazytag preview …“ oder in der JSON „geprueft“ zurücksetzen.",
        "en": 'Run preview again or reset "geprueft" in the JSON.',
    },
    "preview.overwrite_prompt": {
        "de": "{path} existiert bereits — überschreiben? [y/N] ",
        "en": "{path} already exists — overwrite? [y/N] ",
    },
    "preview.exists": {
        "de": "Ausgabedatei existiert: {path}",
        "en": "Output file exists: {path}",
    },
    "preview.summary": {
        "de": "Vorschau: {count} JPEG(s) unter {root}",
        "en": "Preview: {count} JPEG(s) under {root}",
    },
    "preview.reused": {
        "de": "    → übersprungen (unverändert, Vorschau wiederverwendet)",
        "en": "    → skipped (unchanged, reused prior preview)",
    },
    "preview.analyzing": {"de": "    → analysiere …", "en": "    → analyzing …"},
    "preview.error": {"de": "    → Fehler: {err}", "en": "    → error: {err}"},
    "preview.suggestion_count": {
        "de": "    → {count} Vorschlag/Vorschläge",
        "en": "    → {count} suggestion(s)",
    },
    "preview.fingerprint_error": {
        "de": "Fingerabdruck nicht lesbar: {err}",
        "en": "Cannot read fingerprint: {err}",
    },
    "apply.file_not_found": {
        "de": "Datei nicht gefunden",
        "en": "File not found",
    },
    "apply.fingerprint": {
        "de": "Fingerabdruck: {err}",
        "en": "Fingerprint: {err}",
    },
    "apply.file_changed": {
        "de": "Datei hat sich seit der Vorschau geändert — neue Vorschau nötig",
        "en": "File changed since preview — run preview again",
    },
    "apply.iptc_mismatch": {
        "de": "IPTC-Tags weichen von der Vorschau ab — neue Vorschau nötig",
        "en": "IPTC tags differ from preview — run preview again",
    },
    "apply.no_new_tags": {
        "de": "Keine neuen Tags (bereits vorhanden)",
        "en": "No new tags (already present)",
    },
    "apply.dry_run_add": {
        "de": "Trockenlauf: würde hinzufügen: {tags}",
        "en": "Dry run: would add: {tags}",
    },
    "apply.verify_failed": {
        "de": "Verifikation fehlgeschlagen; Backup: {backup}",
        "en": "Verification failed; backup: {backup}",
    },
    "apply.ok_backup": {
        "de": "OK (Backup: {backup})",
        "en": "OK (backup: {backup})",
    },
    "analysis.connection_failed": {
        "de": "Verbindung zum Analysedienst fehlgeschlagen: {err}",
        "en": "Connection to analysis service failed: {err}",
    },
    "analysis.http_error": {
        "de": "Analysedienst HTTP {code}: {snippet}",
        "en": "Analysis service HTTP {code}: {snippet}",
    },
    "analysis.invalid_response": {
        "de": "Ungültige Modellantwort: {err}",
        "en": "Invalid model response: {err}",
    },
    "registry.unknown_provider": {
        "de": "Unbekannter Analyse-Anbieter: {provider!r}",
        "en": "Unknown analysis provider: {provider!r}",
    },
}

# Ja/Nein für Überschreiben und Apply-Bestätigung (sprachunabhängig + en)
_YES_ANSWERS = re.compile(r"^(y|yes|j|ja)$", re.IGNORECASE)


def is_affirmative(answer: str) -> bool:
    return bool(_YES_ANSWERS.match(answer.strip()))