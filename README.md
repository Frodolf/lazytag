# lazytag

Linux-Programm zur **lokalen** Verschlagwortung von JPEG-Bildern: ein konfigurierbarer, bildfähiger Analysedienst (erste Anbindung: Qwen in **Strata** unter `http://127.0.0.1:8080`) schlägt **deutsche oder englische** Schlagwörter vor (Einstellung `tag_language` / `LAZYTAG_TAG_LANGUAGE`, Standard `de`). Oberfläche und CLI-Meldungen sind ebenfalls auf Deutsch oder Englisch nutzbar. Nach Prüfung in der Terminaloberfläche werden freigegebene Tags in **IPTC-IIM Keywords** ergänzt (EXIF nur lesen; XMP unangetastet).

Ausführliche Anforderungen, Ablauf und Sicherheitsregeln: [`docs/DESIGN.md`](docs/DESIGN.md).

## Voraussetzungen

| Komponente | Zweck |
|------------|--------|
| Python ≥ 3.11 | Programm und Abhängigkeiten |
| [ExifTool](https://exiftool.org/) | IPTC lesen/schreiben |
| [Chafa](https://github.com/hpjansson/chafa) | Bildvorschau in der Prüfung |
| Lokaler Analysedienst | Standard: Strata auf `127.0.0.1:8080` |

Keine Cloud-Dienste, kein automatisches Modell-Download — nur explizit lokale Endpunkte.

**Debian/Ubuntu (Beispiel):**

```bash
sudo apt install python3 python3-venv exiftool chafa pipx
pipx ensurepath   # einmalig; Shell neu starten oder .profile sourcen
```

## Ausprobieren (einfache Installation)

Im geklonten Projektverzeichnis:

```bash
./scripts/install.sh
```

Das Skript nutzt **pipx**, falls vorhanden — dann heißt der Befehl einfach `lazytag`, ohne `source .venv`. Ohne pipx legt es ein lokales `.venv` an und erklärt die Aktivierung.

**Alternativ nur pipx** (wenn du das Skript nicht brauchst):

```bash
pipx install /pfad/zu/lazytag
```

**Ohne Strata sofort testen** (fester Test-Adapter, keine Bildanalyse):

```bash
LAZYTAG_PROVIDER=test lazytag preview ./fotos -o vorschlaege.json
```

## Entwicklung

Editable Install mit Test-Tools (`pytest`, `ruff`):

```bash
cd /pfad/zu/lazytag
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Nach Änderungen am Code reicht oft `pip install -e .` (editable install).

## Konfiguration

1. **TOML** (empfohlen): [`config.toml.example`](config.toml.example) nach `~/.config/lazytag/config.toml` kopieren oder `lazytag.toml` im Arbeitsverzeichnis anlegen. Lokale `lazytag.toml` überschreibt die Benutzerdatei.
   - `[paths]`: `foto_verzeichnis`, `pruefdatei` für `lazytag` ohne Argumente
   - `[ui]`: `main = "textual"` (Standard) oder `"classic"`
   - `[analysis]`: Anbieter, Strata-URL, Modell; optional `tag_language = "en"`
   - `[locale]` / `[ui]`: `language = "en"` für englische Oberfläche (siehe Beispieldatei)
2. **Umgebung** (überschreibt TOML): `LAZYTAG_PROVIDER`, `LAZYTAG_STRATA_BASE_URL`, `LAZYTAG_STRATA_MODEL`, `LAZYTAG_REQUEST_TIMEOUT_S`, `LAZYTAG_MAX_TAGS`, `LAZYTAG_UI`, `LAZYTAG_LANGUAGE` (UI + Tags), `LAZYTAG_UI_LANGUAGE`, `LAZYTAG_TAG_LANGUAGE`, optional `LAZYTAG_CONFIG`

**Englisch:** `LAZYTAG_LANGUAGE=en lazytag` oder `lazytag --lang en` (auch bei Unterbefehlen). Ohne Einstellung gilt `$LANG` (z. B. `en_US.UTF-8`).

## Bedienung

**Regulärer Einstieg — nur `lazytag` (Textual):**

```bash
lazytag
lazytag /pfad/zu/fotos   # optional: Foto-Wurzelverzeichnis für diese Sitzung
```

Zifferntasten **1–6**: Verzeichnis, Prüfdatei, Vorschau, Prüfen, Trockenlauf, Übernahme. **6** schreibt IPTC (mit Backup unter `.lazytag/backups/`). In der Prüfung (**4**): neue Tags sind standardmäßig freigegeben (✓), **`[LLM/GPS]`**-Ortsvorschläge nicht.

Klassisches Textmenü: `[ui] main = "classic"` in der Config.

**Unterbefehle (Automatisierung / Skripte):**

```bash
lazytag preview [PATH] -o vorschlaege.json
lazytag review vorschlaege.json [--ui classic|textual]
lazytag apply vorschlaege.json --dry-run
lazytag apply vorschlaege.json
```

Ohne Verzeichnisargument gilt das **aktuelle Arbeitsverzeichnis** (nicht das Skriptverzeichnis). Unterbefehlsnamen bleiben englisch (`preview`, `review`, `apply`); Oberfläche und Tag-Sprache sind konfigurierbar (siehe oben).

Strata-Bildanfragen bitte lokal gegen `127.0.0.1:8080` verifizieren.