from __future__ import annotations

from typing import Protocol

from lazytag.analysis.types import AnalysisResult, ImageAnalysisRequest


class ImageAnalyzer(Protocol):
    """Interne Schnittstelle — TUI/IPTC kennen keinen konkreten Anbieter."""

    def settings_fingerprint(self) -> str:
        """Stabiler Hash der Analyseeinstellungen für Wiederaufnahme/Sprünge."""

    def analyze(self, request: ImageAnalysisRequest) -> AnalysisResult: ...