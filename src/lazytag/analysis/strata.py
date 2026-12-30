"""Strata — OpenAI-kompatible Chat-Completions mit Bildeingabe."""

from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
from pathlib import Path

import httpx

from lazytag.analysis.locality import assert_local_base_url, local_httpx_client
from lazytag.analysis.response_parse import parse_tags_from_model_text
from lazytag.analysis.tag_validate import limit_and_validate_tags
from lazytag.analysis.types import AnalysisResult, ImageAnalysisRequest
from lazytag.i18n import normalize_language as norm_lang
from lazytag.i18n import tr

_PROMPT_VERSION = "keywords-v2"


def _system_prompt(max_tags: int, tag_language: str) -> str:
    lang = norm_lang(tag_language)
    if lang == "en":
        return (
            "You describe photos for IPTC keywording. "
            f"Suggest at most {max_tags} short English keywords. "
            "No person names, no speculative events. "
            "If a landmark is clearly visible, you may name place and subject. "
            "When GPS coordinates are supplied as a hint, you may suggest a possible "
            "place name only if plausible; otherwise stay general. "
            "Place names from GPS are unreliable. "
            'Reply only as a JSON array of objects: '
            '{"tag": "...", "ort_aus_gps": false}. '
            'Set ort_aus_gps to true only for a place name mainly inferred from GPS.'
        )
    return (
        "Du beschreibst Fotos für die IPTC-Verschlagwortung. "
        f"Schlage höchstens {max_tags} kurze deutsche Schlagwörter vor. "
        "Keine Personennamen, keine spekulativen Ereignisse. "
        "Bei erkennbaren Sehenswürdigkeiten dürfen Ort und Motiv genannt werden. "
        "Wenn GPS-Koordinaten als Hinweis geliefert werden, darfst du einen möglichen "
        "Ortsnamen vorschlagen — nur wenn plausibel; sonst allgemein bleiben. "
        "Ortsnamen aus GPS sind unsicher. "
        'Antworte ausschließlich als JSON-Array von Objekten: '
        '{"tag": "...", "ort_aus_gps": false}. '
        'Setze ort_aus_gps nur true für einen vermuteten Ortsnamen, der vor allem '
        "aus den GPS-Koordinaten stammt."
    )


def _user_text(request: ImageAnalysisRequest, tag_language: str) -> str:
    lang = norm_lang(tag_language)
    if lang == "en":
        parts = ["Analyze the image and suggest English IPTC keywords."]
        existing_label = "Existing IPTC tags (do not repeat)"
        gps_tpl = (
            "EXIF GPS hint (unreliable): latitude {lat:.5f}, longitude {lon:.5f}."
        )
    else:
        parts = ["Analysiere das Bild und schlage deutsche IPTC-Schlagwörter vor."]
        existing_label = "Vorhandene IPTC-Tags (nicht wiederholen)"
        gps_tpl = (
            "EXIF-GPS-Hinweis (unzuverlässig): Breite {lat:.5f}, Länge {lon:.5f}."
        )
    if request.existing_iptc_tags:
        parts.append(existing_label + ": " + ", ".join(request.existing_iptc_tags))
    if request.gps is not None:
        c = request.gps.coordinates
        parts.append(gps_tpl.format(lat=c.latitude, lon=c.longitude))
    return " ".join(parts)


def _image_data_url(path: Path) -> str:
    mime, _ = mimetypes.guess_type(path.name)
    if mime is None:
        mime = "image/jpeg"
    raw = path.read_bytes()
    b64 = base64.standard_b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


class StrataImageAnalyzer:
    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_s: float,
        tag_language: str = "de",
    ) -> None:
        assert_local_base_url(base_url)
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_s = timeout_s
        self._tag_language = norm_lang(tag_language)

    def settings_fingerprint(self) -> str:
        payload = json.dumps(
            {
                "provider": "strata",
                "model": self._model,
                "base_url": self._base_url,
                "prompt": _PROMPT_VERSION,
                "tag_language": self._tag_language,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    def analyze(self, request: ImageAnalysisRequest) -> AnalysisResult:
        url = f"{self._base_url}/chat/completions"
        body = {
            "model": self._model,
            "messages": [
                {
                    "role": "system",
                    "content": _system_prompt(request.max_tags, self._tag_language),
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": _user_text(request, self._tag_language)},
                        {
                            "type": "image_url",
                            "image_url": {"url": _image_data_url(request.image_path)},
                        },
                    ],
                },
            ],
            "max_tokens": 512,
            "temperature": 0.2,
        }
        try:
            with local_httpx_client(self._timeout_s) as client:
                response = client.post(url, json=body)
        except httpx.HTTPError as exc:
            return AnalysisResult(
                error=tr("analysis.connection_failed", err=exc)
            )

        if response.status_code != 200:
            snippet = (response.text or "")[:400]
            return AnalysisResult(
                error=tr("analysis.http_error", code=response.status_code, snippet=snippet)
            )

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            return AnalysisResult(error=tr("analysis.invalid_response", err=exc))

        if not isinstance(content, str):
            content = str(content)

        parsed = parse_tags_from_model_text(content)
        return limit_and_validate_tags(parsed, max_tags=request.max_tags)