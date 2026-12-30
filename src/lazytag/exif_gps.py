"""EXIF-GPS nur lesen — Hinweis fürs Modell, nicht für IPTC oder Prüfdatei."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from lazytag.subprocess_util import require_executable, run_checked


@dataclass(frozen=True, slots=True)
class GpsCoordinates:
    latitude: float
    longitude: float


def _parse_coord(value: str | float | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    # ExifTool liefert z. B. "52 deg 31' 12.00\" N"
    m = re.search(r"([0-9.]+)\s*deg", text)
    if not m:
        try:
            return float(text)
        except ValueError:
            return None
    degrees = float(m.group(1))
    minutes_m = re.search(r"(\d+(?:\.\d+)?)\s*'", text)
    seconds_m = re.search(r'(\d+(?:\.\d+)?)\s*"', text)
    minutes = float(minutes_m.group(1)) if minutes_m else 0.0
    seconds = float(seconds_m.group(1)) if seconds_m else 0.0
    decimal = degrees + minutes / 60.0 + seconds / 3600.0
    if " S" in text or text.endswith("S"):
        decimal = -decimal
    if " W" in text or text.endswith("W"):
        decimal = -decimal
    return decimal


def read_gps(path: Path) -> tuple[GpsCoordinates | None, str | None]:
    """
    GPS aus EXIF lesen. Rückgabe (Koordinaten oder None, optionaler Hinweistext bei Fehler).
    """
    argv = [
        require_executable("exiftool"),
        "-GPSLatitude",
        "-GPSLongitude",
        "-json",
        str(path),
    ]
    try:
        result = run_checked(argv, timeout_s=60.0)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        return None, f"GPS-Lesen fehlgeschlagen: {exc}"

    rows = json.loads(result.stdout or "[]")
    if not rows:
        return None, None
    row = rows[0]
    lat = _parse_coord(row.get("GPSLatitude"))
    lon = _parse_coord(row.get("GPSLongitude"))
    if lat is None or lon is None:
        return None, "GPS-Koordinaten unvollständig oder ungültig"
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return None, "GPS-Koordinaten außerhalb gültiger Bereiche"
    return GpsCoordinates(latitude=lat, longitude=lon), None