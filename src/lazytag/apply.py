"""Freigegebene Tags in IPTC schreiben — mit Fingerabdruck-Prüfung und Backup."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from lazytag.backup import create_backup
from lazytag.fingerprint import file_fingerprint
from lazytag.i18n import tr
from lazytag.iptc import IptcError, append_iptc_keywords, read_iptc_keywords, validate_new_keywords
from lazytag.paths import PathSecurityError, resolve_root
from lazytag.review_file import (
    BildEintrag,
    BildStatus,
    load_pruefdatei,
    resolve_bild_pfad,
)


@dataclass
class ApplyLineResult:
    datei: str
    ok: bool
    message: str
    added: list[str]


def _freigegebene_tags(eintrag: BildEintrag) -> list[str]:
    return [v.tag for v in eintrag.vorschlaege if v.freigegeben]


def run_apply(pruefdatei_path: Path, *, dry_run: bool = False) -> list[ApplyLineResult]:
    pruef = load_pruefdatei(pruefdatei_path)
    root = resolve_root(Path(pruef.wurzelverzeichnis))
    results: list[ApplyLineResult] = []

    for eintrag in pruef.bilder:
        if eintrag.status != BildStatus.OK:
            results.append(
                ApplyLineResult(eintrag.datei, False, f"Status: {eintrag.status.value}", [])
            )
            continue
        tags = _freigegebene_tags(eintrag)
        if not tags:
            continue

        try:
            pfad = resolve_bild_pfad(pruef, eintrag)
        except PathSecurityError as exc:
            results.append(ApplyLineResult(eintrag.datei, False, str(exc), []))
            continue

        if not pfad.is_file():
            results.append(
                ApplyLineResult(eintrag.datei, False, tr("apply.file_not_found"), [])
            )
            continue

        try:
            fp = file_fingerprint(pfad)
        except OSError as exc:
            results.append(
                ApplyLineResult(eintrag.datei, False, tr("apply.fingerprint", err=exc), [])
            )
            continue

        if fp != eintrag.dateifingerabdruck:
            results.append(
                ApplyLineResult(
                    eintrag.datei,
                    False,
                    tr("apply.file_changed"),
                    [],
                )
            )
            continue

        try:
            current = read_iptc_keywords(pfad)
        except IptcError as exc:
            results.append(ApplyLineResult(eintrag.datei, False, str(exc), []))
            continue

        if current != eintrag.vorhandene_iptc_tags:
            results.append(
                ApplyLineResult(
                    eintrag.datei,
                    False,
                    tr("apply.iptc_mismatch"),
                    [],
                )
            )
            continue

        try:
            to_add = validate_new_keywords(current, tags)
        except IptcError as exc:
            results.append(ApplyLineResult(eintrag.datei, False, str(exc), []))
            continue

        if not to_add:
            results.append(
                ApplyLineResult(eintrag.datei, True, tr("apply.no_new_tags"), [])
            )
            continue

        if dry_run:
            results.append(
                ApplyLineResult(
                    eintrag.datei,
                    True,
                    tr("apply.dry_run_add", tags=", ".join(to_add)),
                    to_add,
                )
            )
            continue

        try:
            backup = create_backup(pfad, root, eintrag.datei)
            append_iptc_keywords(pfad, to_add)
            after = read_iptc_keywords(pfad)
        except (IptcError, OSError) as exc:
            results.append(ApplyLineResult(eintrag.datei, False, str(exc), []))
            continue

        missing = [t for t in to_add if t not in after]
        if missing:
            results.append(
                ApplyLineResult(
                    eintrag.datei,
                    False,
                    tr("apply.verify_failed", backup=backup),
                    to_add,
                )
            )
        else:
            results.append(
                ApplyLineResult(
                    eintrag.datei,
                    True,
                    tr("apply.ok_backup", backup=backup),
                    to_add,
                )
            )

    return results