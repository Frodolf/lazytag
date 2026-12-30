"""Austauschbare Analysedienste (Adapter)."""

from lazytag.analysis.registry import build_analyzer
from lazytag.analysis.types import AnalysisResult, GpsHint, ImageAnalysisRequest

__all__ = [
    "AnalysisResult",
    "GpsHint",
    "ImageAnalysisRequest",
    "build_analyzer",
]