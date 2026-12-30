"""Vorschau: JPEGs finden, IPTC/GPS lesen, analysieren, Prüfdatei schreiben."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

from lazytag.analysis import build_analyzer
from lazytag.analysis.types import GpsHint, ImageAnalysisRequest
from lazytag.config import Settings, load_settings
from lazytag.discovery import iter_jpeg_files
from lazytag.exif_gps import read_gps
from lazytag.fingerprint import file_fingerprint
from lazytag.i18n import is_affirmative, tr
from lazytag.iptc import IptcError, read_iptc_keywords
from lazytag.paths import relative_posix_path, resolve_root
from lazytag.progress import ProgressFn, stderr_progress
from lazytag.review_file import (
    REVIEW_FILE_VERSION,
    BildEintrag,
    BildStatus,
    Pruefdatei,
    TagHerkunft,
    TagVorschlag,
    load_pruefdatei,
    save_pruefdatei,
)


def _confirm_overwrite(output: Path) -> bool:
    if not output.exists():
        return True
    if not sys.stdin.isatty():
        return False
    answer = input(tr("preview.overwrite_prompt", path=output)).strip().lower()
    return is_affirmative(answer)


def _reuse_entry(
    existing: BildEintrag | None,
    fingerprint: str,
    analyse_fp: str,
) -> bool:
    if existing is None:
        return False
    if existing.dateifingerabdruck != fingerprint:
        return False
    return existing.status == BildStatus.OK


def run_preview(
    root: Path,
    output: Path,
    *,
    settings: Settings | None = None,
    force: bool = False,
    merge_existing: bool = True,
    on_progress: ProgressFn = None,
) -> Pruefdatei:
    """
    Vorschau ausführen. Bestehende Prüfdatei kann für unveränderte Bilder wiederverwendet werden.
    """
    settings = settings or load_settings()
    root_resolved = resolve_root(root)
    analyzer = build_analyzer(settings)
    analyse_fp = analyzer.settings_fingerprint()

    prior: Pruefdatei | None = None
    prior_index: dict[str, BildEintrag] = {}
    if merge_existing and output.exists():
        prior = load_pruefdatei(output)
        if Path(prior.wurzelverzeichnis).resolve() != root_resolved:
            prior = None
        else:
            prior_index = prior.index_by_datei()

    if output.exists() and not merge_existing and not force and not _confirm_overwrite(output):
        raise FileExistsError(tr("preview.exists", path=output))

    report: Callable[[str], None] = on_progress or stderr_progress
    image_paths = sorted(iter_jpeg_files(root_resolved))
    total = len(image_paths)
    report(tr("preview.summary", count=total, root=root_resolved))

    bilder: list[BildEintrag] = []
    for index, image_path in enumerate(image_paths, start=1):
        rel = relative_posix_path(root_resolved, image_path)
        report(f"[{index}/{total}] {rel}")
        try:
            fp = file_fingerprint(image_path)
        except OSError as exc:
            bilder.append(
                BildEintrag(
                    datei=rel,
                    dateifingerabdruck="",
                    status=BildStatus.FEHLER,
                    fehler=tr("preview.fingerprint_error", err=exc),
                )
            )
            continue

        old = prior_index.get(rel)
        if (
            _reuse_entry(old, fp, analyse_fp)
            and old is not None
            and prior is not None
            and prior.analyse_fingerabdruck == analyse_fp
        ):
            report(tr("preview.reused"))
            bilder.append(old)
            continue

        try:
            existing_tags = read_iptc_keywords(image_path)
        except IptcError as exc:
            bilder.append(
                BildEintrag(
                    datei=rel,
                    dateifingerabdruck=fp,
                    status=BildStatus.FEHLER,
                    fehler=str(exc),
                )
            )
            continue

        gps, gps_note = read_gps(image_path)
        gps_hint = GpsHint(coordinates=gps, note=gps_note) if gps else None

        report(tr("preview.analyzing"))
        result = analyzer.analyze(
            ImageAnalysisRequest(
                image_path=image_path,
                existing_iptc_tags=existing_tags,
                gps=gps_hint,
                max_tags=settings.max_tags_per_image,
            )
        )

        if not result.ok:
            report(tr("preview.error", err=result.error))
            bilder.append(
                BildEintrag(
                    datei=rel,
                    dateifingerabdruck=fp,
                    vorhandene_iptc_tags=existing_tags,
                    status=BildStatus.FEHLER,
                    fehler=result.error,
                )
            )
            continue

        report(tr("preview.suggestion_count", count=len(result.tags)))
        vorschlaege = [
            TagVorschlag(
                tag=t.text,
                # Allgemeine Vorschläge vorausgewählt; Ortsnamen aus GPS extra prüfen (DESIGN).
                freigegeben=not t.from_gps_hint,
                herkunft=TagHerkunft.LLM_GPS if t.from_gps_hint else TagHerkunft.LLM,
            )
            for t in result.tags
        ]
        fehler_parts: list[str] = []
        if gps_note:
            fehler_parts.append(gps_note)
        bilder.append(
            BildEintrag(
                datei=rel,
                dateifingerabdruck=fp,
                vorhandene_iptc_tags=existing_tags,
                vorschlaege=vorschlaege,
                status=BildStatus.OK,
                fehler="; ".join(fehler_parts) if fehler_parts else None,
            )
        )

    pruef = Pruefdatei(
        version=REVIEW_FILE_VERSION,
        wurzelverzeichnis=str(root_resolved),
        analyse_fingerabdruck=analyse_fp,
        bilder=bilder,
    )
    save_pruefdatei(output, pruef)
    return pruef