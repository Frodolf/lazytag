"""Deterministischer Adapter für Tests und Offline-Entwicklung."""

from __future__ import annotations

import hashlib

from lazytag.analysis.tag_validate import limit_and_validate_tags
from lazytag.analysis.types import AnalysisResult, ImageAnalysisRequest, SuggestedTag
from lazytag.i18n import normalize_language

_PROMPT_VERSION = "test-v2"


class TestImageAnalyzer:
    def __init__(self, *, tag_language: str = "de") -> None:
        self._tag_language = normalize_language(tag_language)

    def settings_fingerprint(self) -> str:
        payload = f"{_PROMPT_VERSION}-{self._tag_language}"
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    def analyze(self, request: ImageAnalysisRequest) -> AnalysisResult:
        if self._tag_language == "en":
            base = [
                SuggestedTag(text="Test image"),
                SuggestedTag(text=request.image_path.stem or "Photo"),
            ]
            gps_label = "Place (LLM/GPS suggestion)"
        else:
            base = [
                SuggestedTag(text="Testbild"),
                SuggestedTag(text=request.image_path.stem or "Foto"),
            ]
            gps_label = "Ort (LLM/GPS-Vorschlag)"
        if request.gps is not None:
            base.append(
                SuggestedTag(
                    text=gps_label,
                    from_gps_hint=True,
                )
            )
        return limit_and_validate_tags(base, max_tags=request.max_tags)