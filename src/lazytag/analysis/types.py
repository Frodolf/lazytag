from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from lazytag.exif_gps import GpsCoordinates


@dataclass(frozen=True, slots=True)
class GpsHint:
    coordinates: GpsCoordinates
    note: str | None = None  # z. B. Parse-Warnung aus preview


@dataclass(frozen=True, slots=True)
class ImageAnalysisRequest:
    image_path: Path
    existing_iptc_tags: list[str]
    gps: GpsHint | None = None
    max_tags: int = 10


@dataclass(frozen=True, slots=True)
class SuggestedTag:
    text: str
    from_gps_hint: bool = False


@dataclass(frozen=True, slots=True)
class AnalysisResult:
    tags: list[SuggestedTag] = field(default_factory=list)
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None