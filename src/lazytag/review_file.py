"""Prüfdatei (JSON) — Ergebnisse und Freigaben maschinenlesbar."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from lazytag.paths import resolve_under_root

REVIEW_FILE_VERSION = 1


class BildStatus(str, Enum):
    OK = "ok"
    FEHLER = "fehler"
    UEBERSPRUNGEN = "uebersprungen"


class TagHerkunft(str, Enum):
    """Woher ein Vorschlag stammt — für Anzeige in review (GPS besonders prüfen)."""

    LLM = "llm"
    LLM_GPS = "llm_gps"
    MANUELL = "manuell"


@dataclass
class TagVorschlag:
    tag: str
    # Standard an — Nutzer deaktiviert Ausreißer; GPS-Tags werden in preview separat gesetzt.
    freigegeben: bool = True
    herkunft: TagHerkunft = TagHerkunft.LLM

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TagVorschlag:
        herkunft_raw = data.get("herkunft", TagHerkunft.LLM.value)
        try:
            herkunft = TagHerkunft(str(herkunft_raw))
        except ValueError:
            herkunft = TagHerkunft.LLM
        default_freigegeben = herkunft != TagHerkunft.LLM_GPS
        if "freigegeben" in data:
            freigegeben = bool(data["freigegeben"])
        else:
            freigegeben = default_freigegeben
        return cls(
            tag=str(data["tag"]),
            freigegeben=freigegeben,
            herkunft=herkunft,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "tag": self.tag,
            "freigegeben": self.freigegeben,
            "herkunft": self.herkunft.value,
        }


@dataclass
class BildEintrag:
    datei: str
    dateifingerabdruck: str
    vorhandene_iptc_tags: list[str] = field(default_factory=list)
    vorschlaege: list[TagVorschlag] = field(default_factory=list)
    status: BildStatus = BildStatus.OK
    fehler: str | None = None
    geprueft: bool = False  # review: Liste für dieses Bild bestätigt?

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BildEintrag:
        status_raw = data.get("status", BildStatus.OK.value)
        try:
            status = BildStatus(str(status_raw))
        except ValueError:
            status = BildStatus.OK
        vorschlaege = [TagVorschlag.from_dict(v) for v in data.get("vorschlaege", [])]
        return cls(
            datei=str(data["datei"]),
            dateifingerabdruck=str(data.get("dateifingerabdruck", "")),
            vorhandene_iptc_tags=[str(t) for t in data.get("vorhandene_iptc_tags", [])],
            vorschlaege=vorschlaege,
            status=status,
            fehler=data.get("fehler"),
            geprueft=bool(data.get("geprueft", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "datei": self.datei,
            "dateifingerabdruck": self.dateifingerabdruck,
            "vorhandene_iptc_tags": self.vorhandene_iptc_tags,
            "vorschlaege": [v.to_dict() for v in self.vorschlaege],
            "status": self.status.value,
            "geprueft": self.geprueft,
        }
        if self.fehler:
            out["fehler"] = self.fehler
        return out


@dataclass
class Pruefdatei:
    version: int
    wurzelverzeichnis: str
    analyse_fingerabdruck: str
    bilder: list[BildEintrag] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Pruefdatei:
        bilder = [BildEintrag.from_dict(b) for b in data.get("bilder", [])]
        return cls(
            version=int(data.get("version", REVIEW_FILE_VERSION)),
            wurzelverzeichnis=str(data["wurzelverzeichnis"]),
            analyse_fingerabdruck=str(data.get("analyse_fingerabdruck", "")),
            bilder=bilder,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "wurzelverzeichnis": self.wurzelverzeichnis,
            "analyse_fingerabdruck": self.analyse_fingerabdruck,
            "bilder": [b.to_dict() for b in self.bilder],
        }

    def index_by_datei(self) -> dict[str, BildEintrag]:
        return {b.datei: b for b in self.bilder}


def load_pruefdatei(path: Path) -> Pruefdatei:
    with path.open(encoding="utf-8") as handle:
        return Pruefdatei.from_dict(json.load(handle))


def save_pruefdatei(path: Path, data: Pruefdatei) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data.to_dict(), ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8")


def resolve_bild_pfad(pruef: Pruefdatei, eintrag: BildEintrag) -> Path:
    root = Path(pruef.wurzelverzeichnis)
    return resolve_under_root(root, eintrag.datei)