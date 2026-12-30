# Agent-Hinweise (lazytag)

**Ziel:** Lokale JPEG-Verschlagwortung über **austauschbare** lokale Analysedienste (erster Adapter: Strata/Qwen); Tag-Vorschläge (de/en) in der **TUI** oder per `review` prüfen; freigegebene **IPTC-IIM Keywords** nur über `apply`/bestätigte Übernahme. UI-Sprache de/en (`LAZYTAG_LANGUAGE`, `--lang`).

| Referenz | Inhalt |
|----------|--------|
| [docs/DESIGN.md](docs/DESIGN.md) | Anforderungen, TUI/CLI, Adapter, Sicherheit |
| [.cursor/rules/](.cursor/rules/) | Kurzregeln für Cursor |

**Einstieg:** `lazytag` / `lazytag [PATH]` (TUI) · Automatisierung: `preview` → `review` → `apply` (`--dry-run` an Kopien zuerst).

**Code:** `src/lazytag/` · **Install:** Ausprobieren `./scripts/install.sh` (pipx) · Entwicklung `pip install -e ".[dev]"` · **Priorität:** Sicherheit und Performance.