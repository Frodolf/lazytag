# Design: Lokale Verschlagwortung von JPEG-Bildern

**Status:** Umgesetzt — Textual-TUI (Standard), klassisches Textmenü optional; `preview` / `review` / `apply`; Test- und Strata-Adapter; Konfiguration per TOML und `LAZYTAG_*`; Lokalitätsprüfung für HTTP. Strata-Bildanfragen bitte lokal gegen die eigene Installation verifizieren.  
**Programmname:** `lazytag` · **Code:** `src/lazytag/` · **Tests:** `tests/` (pytest)

## Ziel

Ein Linux-Kommandozeilenprogramm analysiert lokale JPEG-Bilder mithilfe eines lokal betriebenen, bildfähigen KI-Modells. Als erste Anbindung dient Qwen in Strata; andere lokale Dienste sollen sich ergänzen lassen. Das Programm schlägt konfigurierbar deutsche oder englische Schlagwörter vor, die nach Prüfung durch den Benutzer zu den bestehenden IPTC-Schlagwörtern hinzugefügt werden können. Die Terminaloberfläche ist in beiden Sprachen nutzbar.

Die Bilder liegen in Verzeichnissen; eine Fotoverwaltung ist nicht erforderlich. Im Mittelpunkt steht eine interaktive Terminaloberfläche (TUI) für den gesamten Arbeitsablauf. Eine separate grafische Desktop-Oberfläche ist nicht vorgesehen.

## Anforderungen und Grenzen

- Ausschließlich JPEG-Dateien (`.jpg`, `.jpeg`, unabhängig von Groß-/Kleinschreibung) verarbeiten.
- Verzeichnisse rekursiv durchsuchen. Ein optionaler Verzeichnisparameter legt das Wurzelverzeichnis fest; ohne ihn gilt das aktuelle Arbeitsverzeichnis, **nicht** das Verzeichnis des Skripts.
- Ausschließlich **IPTC-IIM Keywords** als Schlagwörter lesen und schreiben. Vorhandene IPTC-Tags erhalten und nur um freigegebene, neue Tags ergänzen.
- XMP weder für Entscheidungen auslesen noch gezielt verändern. Bereits vorhandene XMP-Daten und XMP-Begleitdateien bleiben unangetastet.
- Vorhandene EXIF-GPS-Koordinaten aus JPEGs lesen und dem Modell als Hinweis für einen Ortsnamen übergeben. EXIF wird dabei nur gelesen, nicht verändert; XMP bleibt auch hierfür unberücksichtigt. Ein lokaler Reverse-Geocoder ist eine spätere Option.
- Bilder und Anfragen bleiben lokal. Der erste Anbieter Strata ist standardmäßig unter `http://127.0.0.1:8080/v1` erreichbar. Keine Cloud-Dienste und kein automatisches Herunterladen von Modellen.
- Der Analysedienst ist austauschbar: Anbieter, lokale Adresse und bildfähiges Modell konfigurierbar, ohne die Oberfläche oder IPTC-Verarbeitung zu ändern.
- Vorschau und Übernahme sind getrennte Schritte. Die Vorschau verändert keine Bilddateien oder Metadaten.
- Eine interaktive Prüfung zeigt jedes Bild über Chafa im Terminal und erlaubt es, neue Tag-Vorschläge zu entfernen oder zu ergänzen. Vorhandene IPTC-Tags bleiben dabei unverändert.
- Der reguläre Einstieg ist die Terminaloberfläche; Befehle und Argumente bleiben für gezielte Aufrufe und Automatisierung verfügbar.
- Fehler einzelner Dateien melden und protokollieren, ohne unbeabsichtigt andere Dateien zu verändern.

Nicht im Umfang: RAW, HEIC und andere Bildformate, Personenerkennung, GUI und Integration in eine bestimmte Fotoverwaltung. Konkrete Orte und Sehenswürdigkeiten dürfen bei klar erkennbaren Bildmerkmalen vorgeschlagen werden; unbegründetes Raten von Identitäten, Orten oder Ereignissen ist nicht erwünscht.

## Vorgesehener Ablauf

1. Einen kleinen, repräsentativen Testbestand auswählen, auch mit bereits gesetzten IPTC-Tags.
2. Vorschau ausführen: JPEGs finden, IPTC-Tags und gegebenenfalls EXIF-GPS-Koordinaten lesen, Bilder analysieren und Vorschläge in einer separaten Prüfdatei speichern. Für jedes Bild werden bestehende Tags, Vorschläge und etwaige Fehler festgehalten.
3. Vorschläge interaktiv im Terminal prüfen und bearbeiten; nur bestätigte Tags werden freigegeben.
4. Die Übernahme zunächst an **Kopien** testen. Vorhandene IPTC-Tags und XMP-Daten vor und nach der Änderung vergleichen.
5. Erst nach erfolgreichem Test und einer externen Sicherung die freigegebenen Vorschläge für die Originale übernehmen.

## CLI-Entwurf

Ohne Unterbefehl startet `lazytag` die Terminaloberfläche (**Textual**, sofern installiert). Optional kann dabei ein Bildverzeichnis angegeben werden; andernfalls gelten Pfade aus Konfiguration bzw. das aktuelle Arbeitsverzeichnis:

```bash
lazytag
lazytag /pfad/zu/fotos
lazytag --lang en
```

Die folgenden Unterbefehle bleiben für gezielte Aufrufe verfügbar. Befehle und Optionen verwenden englische Begriffe; die Sprache der vorgeschlagenen Tags und der interaktiven Oberfläche ist konfigurierbar (Standard Deutsch, siehe Abschnitt „Konfiguration“).

```bash
lazytag preview
lazytag preview /pfad/zu/fotos --output vorschlaege.json
lazytag preview --force              # Ausgabe überschreiben ohne Nachfrage
lazytag preview --no-merge           # keine Wiederverwendung alter Einträge
lazytag review vorschlaege.json
lazytag review vorschlaege.json --ui textual
lazytag apply vorschlaege.json --dry-run
lazytag apply vorschlaege.json
```

`preview` verwendet standardmäßig das aktuelle Arbeitsverzeichnis und verarbeitet Unterverzeichnisse. Existiert die Ausgabedatei bereits, wird standardmäßig **gemerged** (unveränderte Bilder wiederverwendet). Ohne Merge fragt ein TTY interaktiv nach Bestätigung; mit `--force` wird überschrieben. Nicht interaktive Läufe ohne `--force`/`--no-merge` schlagen bei bestehender Datei fehl.

`review` öffnet die Prüfdatei für die interaktive Durchsicht und speichert die bestätigten Entscheidungen dort. Standardoberfläche der CLI ist **classic** (stdin); **textual** nutzt dieselbe Textual-Prüfung wie die Haupt-TUI. Es schreibt keine Bilddateien. Details zur Bedienung stehen im Abschnitt „Interaktive Prüfung“.

`apply` verarbeitet alle Einträge mit `freigegeben: true` (ein `geprueft: true` ist für die Übernahme nicht zwingend). Der Trockenlauf zeigt geplante Änderungen und Validierungsfehler, ohne Bilder zu schreiben. Für nachvollziehbare Zuordnung wird das Wurzelverzeichnis in der Prüfdatei festgehalten; Dateipfade darin sind relativ zu diesem Verzeichnis.

**Textual-Hauptmenü:** Zifferntasten **1–6** (Verzeichnis, Prüfdatei, Vorschau, Prüfen, Trockenlauf, Übernahme) und **q**; Prüfung als eigener Screen. Klassisches Menü über `[ui] main = "classic"`.

## Konfiguration (Umsetzung)

Reihenfolge: Programm-Defaults → TOML-Dateien → Umgebungsvariablen → `--lang` (UI, optional auch Tag-Sprache wenn nicht separat gesetzt).

| Quelle | Inhalt |
|--------|--------|
| `~/.config/lazytag/config.toml` | benutzerweit |
| `./lazytag.toml` im Arbeitsverzeichnis | überschreibt Benutzer-Config |
| `LAZYTAG_CONFIG` | zusätzliche TOML-Datei |

Wichtige Schlüssel (siehe `config.toml.example`):

- `[analysis]`: `provider` (`strata` \| `test`), `base_url`, `model`, `max_tags`, `request_timeout_s`, optional `tag_language`
- `[paths]`: `foto_verzeichnis`, `pruefdatei` für `lazytag` ohne Argumente
- `[ui]`: `main` = `textual` \| `classic`, optional `language`
- `[locale]`: `language` (UI-Basis)

Umgebung (Auszug): `LAZYTAG_PROVIDER`, `LAZYTAG_STRATA_BASE_URL`, `LAZYTAG_STRATA_MODEL`, `LAZYTAG_REQUEST_TIMEOUT_S`, `LAZYTAG_MAX_TAGS`, `LAZYTAG_UI`, `LAZYTAG_LANGUAGE`, `LAZYTAG_UI_LANGUAGE`, `LAZYTAG_TAG_LANGUAGE`.

**Test ohne Analysedienst:** `LAZYTAG_PROVIDER=test` liefert feste Platzhalter-Tags.

## Architektur

- **Dateisuche:** JPEGs unter dem angegebenen Wurzelverzeichnis (`discovery.iter_jpeg_files`). Symbolische Links standardmäßig nicht verfolgen.
- **IPTC-Zugriff:** ExifTool als externes Werkzeug gezielt für IPTC-IIM Keywords (`iptc.py`). XMP und andere Metadaten sind nicht Gegenstand der Verschlagwortung.
- **Geodaten:** EXIF-GPS lesen (`exif_gps.py`) und als Hinweis an das Modell; optionaler Reverse-Geocoder später.
- **Analyseadapter:** Protokoll `ImageAnalyzer` (`analysis/protocol.py`); Registry `strata` und `test` (`analysis/registry.py`). Antworten werden geparst und validiert (`response_parse`, `tag_validate`).
- **HTTP-Lokalität:** Basis-URLs nur Loopback/localhost; `httpx` ohne Umgebungs-Proxy und ohne Redirects (`analysis/locality.py`).
- **Prüfdatei:** JSON-Modell in `review_file.py`; Lesen/Schreiben ohne Bildänderung.
- **Terminaloberfläche:** Textual (`main_textual.py`, `review_textual.py`) oder klassisches Menü (`tui_classic.py`); Chafa für Bildvorschau (`chafa.py`, argv-Liste, kein Shell).
- **Übernahme:** `apply.py` — Fingerabdruck, IPTC-Abgleich, Validierung, Backup, Schreiben, Verifikation.

**Laufzeit:** Python ≥ 3.11, Typer (CLI), Textual (TUI), httpx (Strata). ExifTool und Chafa als Systemprogramme.

### Austauschbare Analysedienste

**Strata (implementiert):** OpenAI-kompatible Chat-Completions.

- Endpunkt: `POST {base_url}/chat/completions` (Default-Basis `http://127.0.0.1:8080/v1`)
- Bildeingabe: `image_url` mit `data:image/jpeg;base64,...`
- Modell, Timeout und Tag-Sprache konfigurierbar
- System-Prompt-Version intern `keywords-v2`; Änderungen fließen in `analyse_fingerabdruck` der Prüfdatei ein (Wiederverwendung bei erneutem `preview` nur bei gleichem Fingerabdruck und unverändertem Datei-Fingerabdruck)

**Testadapter:** Kein Netzwerk; für CI und lokale Abläufe ohne Strata.

Weitere Anbieter: eigener Adapter implementieren und in der Registry registrieren. OpenAI-API-Kompatibilität allein reicht nicht — pro Dienst verifizieren.

Nur explizit lokale Dienste; die URL-Prüfung lehnt Nicht-Loopback-Hosts ab. Bilder und Koordinaten verlassen den Rechner nur an die konfigurierte lokale Basis-URL.

## Interaktive Prüfung

`lazytag review` bzw. TUI-Taste **4** zeigt Bild für Bild eine an die Terminalgröße angepasste Chafa-Vorschau, den Dateinamen und darunter ausschließlich die **neuen** Tags. Existierende IPTC-Tags werden nicht in der Liste bearbeitet oder gelöscht; Duplikate zu vorhandenen IPTC-Werten werden bei `apply` nicht erneut geschrieben.

Die Bedienung orientiert sich an übersichtlichen TUI-Mustern (sichtbare Footer-Hinweise, Fokus in Textual); sie ist nicht 1:1 an OpenCode gebunden.

**Classic (`review --ui classic`, Standard der CLI):**

- Nummer + Enter: Vorschlag entfernen
- `+` / `+Enter`: Tag hinzufügen
- `c` / `c 1 3 …`: bestätigen (alle oder nur genannte Nummern mit `freigegeben`)
- `s` / Leerzeile: Bild überspringen (ohne `geprueft`)
- `q`: speichern und beenden
- `?`: Hilfe erneut

**Textual (`review --ui textual`, TUI-Prüfung):** `space` Freigabe umschalten, `d` löschen, `a` hinzufügen, `c` bestätigen (`geprueft`), `s` überspringen, `q` zurück.

Nach **Bestätigen** wird `geprueft: true` gesetzt; Freigaben (`freigegeben`) werden nach jedem bestätigten Bild in der Prüfdatei gespeichert. `apply` wertet nur `freigegeben` aus.

Ohne Chafa oder ohne TTY bricht `review` (classic) mit Hinweis ab; `preview` und `apply` benötigen Chafa nicht.

## Ortsnamen aus Geodaten

`preview` liest gültige GPS-Koordinaten aus EXIF und übergibt sie dem Modell mit Hinweis auf Unzuverlässigkeit. Das Modell antwortet mit JSON-Objekten inkl. `ort_aus_gps`; solche Tags werden als `herkunft: "llm_gps"` gespeichert, in der Anzeige mit `[LLM/GPS]` markiert und standardmäßig **nicht** freigegeben (`freigegeben: false`). Allgemeine LLM-Tags starten mit `freigegeben: true` — der Nutzer deaktiviert Ausreißer in der Prüfung.

GPS-Koordinaten werden nicht in IPTC oder die Prüfdatei als eigene Felder geschrieben. Hinweise zu ungültigen Koordinaten können im Feld `fehler` des Bildeintrags landen, ohne die übrige Analyse zu blockieren.

## Analyse und Tag-Qualität

Das Modell soll kurze Schlagwörter in der konfigurierten Sprache liefern (max. `max_tags`, Default 10). Vorhandene IPTC-Tags werden im Nutzer-Prompt mitgegeben („nicht wiederholen“). Antworten sind untrusted: JSON-Struktur und Tag-Inhalte werden validiert; Fehler betreffen nur das jeweilige Bild.

## Prüfdatei

JSON, Version 1. Beispiel (gekürzt, Stand Implementierung):

```json
{
  "version": 1,
  "wurzelverzeichnis": "/pfad/zu/fotos",
  "analyse_fingerabdruck": "d0fe397ca6302a0f",
  "bilder": [
    {
      "datei": "urlaub/strand.jpg",
      "dateifingerabdruck": "<SHA-256-ähnlicher Datei-Fingerabdruck>",
      "vorhandene_iptc_tags": ["Urlaub", "Meer"],
      "vorschlaege": [
        {"tag": "Strand", "freigegeben": true, "herkunft": "llm"},
        {"tag": "Berlin", "freigegeben": false, "herkunft": "llm_gps"}
      ],
      "status": "ok",
      "geprueft": false,
      "fehler": null
    }
  ]
}
```

`status`: `ok` \| `fehler` \| `uebersprungen`. `herkunft`: `llm` \| `llm_gps` \| `manuell`. Dateinamen und Tags als Unicode; aufgelöste Pfade müssen unter `wurzelverzeichnis` bleiben (kein Pfadausbruch, keine Symlinks nach außen).

## Sicheres Schreiben

- Vor jeder Übernahme Datei-Fingerabdruck und IPTC-Tags neu lesen; Abweichung zur Prüfdatei → überspringen.
- Nur freigegebene, neue Tags; Duplikate vermeiden (Trim, case-insensitive).
- IPTC: 64 **Bytes** pro Keyword, Kodierung/Umlaute — `validate_new_keywords`; bei unsicherer verlustfreier Darstellung nicht schreiben.
- Backup vor Schreiben unter `<wurzel>/.lazytag/backups/<relativ>.bak.<UTC-Zeitstempel>`; vorhandene Backups werden nie überschrieben (Zähler-Suffix bei Kollision).
- ExifTool nur für Keywords; Verhalten an **Kopien** mit IPTC/XMP weiterhin manuell bzw. in Tests absichern.
- Nach dem Schreiben IPTC erneut lesen; bei Abweichung Fehler melden und Backup nennen.

## Fehlerbehandlung und Wiederholbarkeit

`preview` protokolliert Fortschritt pro Datei (stderr bzw. TUI-Log). Bei bestehender Prüfdatei und gleichem `wurzelverzeichnis` werden unveränderte Bilder mit passendem Datei- und `analyse_fingerabdruck` wiederverwendet. Geänderte Dateien oder geänderte Analyse-Einstellungen/Prompt-Version lösen eine erneute Analyse aus.

`apply` gibt pro Datei eine Zeile aus (Erfolg/Fehler, ggf. Backup-Pfad). Wiederholtes `apply` dupliziert keine Tags, solange IPTC unverändert bleibt.

## Testplan

Automatisiert (pytest): Discovery, Pfadvalidierung, Prüfdatei, Konfiguration, Analyse mit Testadapter, i18n.

Manuell / mit Kopien (weiterhin empfohlen):

- Dateisuche, Symlinks, gemischte Endungen
- Vorschau ohne Bildänderung; Dienstfehler pro Datei
- Strata lokal gegen echte JPEGs; Lokalitätsprüfung (kein externer Host)
- Geodaten und `llm_gps`-Markierung in `review`
- Prüfung: Entfernen, Hinzufügen, Bestätigen, Fortsetzen nach `q`
- IPTC-Erhalt, Byte-Grenze, XMP-Bestand an Kopien
- Backup-Pfade, unterbrochenes Schreiben, fehlende Rechte

## Offene Punkte

1. **ExifTool auf realen Beständen:** Für alle vorkommenden JPEG-Kodierungen nachweislich XMP/EXIF-Erhalt bei Keyword-Schreiben verifizieren (nicht nur Happy-Path-Tests).
2. **Optionaler lokaler Reverse-Geocoder:** Datenquelle, Lizenz und Integration.
3. **Weitere Analysedienste:** Zusätzliche Adapter nach Bedarf; keine zweite URL ohne eigenen Adapter.
4. **Protokolldateien:** Derzeit Fortschritt auf stderr/TUI; dedizierte Log-Dateien sind nicht implementiert.

## Stand der Umsetzung (Referenz)

| Bereich | Module / Befehl |
|---------|------------------|
| CLI / Einstieg | `cli.py`, `__main__.py` |
| TUI | `tui.py`, `main_textual.py`, `tui_classic.py`, `review_textual.py`, `review_session.py` |
| Vorschau | `preview.py` |
| Übernahme | `apply.py`, `backup.py` |
| IPTC / Fingerabdruck | `iptc.py`, `fingerprint.py` |
| Analyse | `analysis/strata.py`, `analysis/test_adapter.py`, … |
| i18n | `i18n.py` (`LAZYTAG_LANGUAGE`, `--lang`) |

Die ursprünglichen Umsetzungsschritte (Gerüst → Adapter → TUI → `apply` an Kopien testen) sind in dieser Reihenfolge umgesetzt; eine erneute Sammlungsverarbeitung bleibt bewusst eine manuelle Entscheidung nach Backup und Tests.