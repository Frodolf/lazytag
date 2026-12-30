from pathlib import Path

from lazytag.analysis.locality import LocalityError, assert_local_base_url
from lazytag.analysis.registry import build_analyzer
from lazytag.analysis.response_parse import parse_tags_from_model_text
from lazytag.analysis.types import ImageAnalysisRequest
from lazytag.config import Settings


def test_locality_rejects_remote() -> None:
    try:
        assert_local_base_url("http://example.com/v1")
        assert False, "expected error"
    except LocalityError:
        pass


def test_parse_tags_json() -> None:
    text = '```json\n[{"tag":"Strand","ort_aus_gps":false}]\n```'
    tags = parse_tags_from_model_text(text)
    assert len(tags) == 1
    assert tags[0].text == "Strand"


def test_parse_multiline_array_with_trailing_commas() -> None:
    text = """[
  {"tag": "Autobahn", "ort_aus_gps": false},
  {"tag": "Jahrmarkt", "ort_aus_gps": false},
]"""
    tags = parse_tags_from_model_text(text)
    assert [t.text for t in tags] == ["Autobahn", "Jahrmarkt"]


def test_parse_does_not_use_bracket_lines_as_tags() -> None:
    """Regression: kaputtes JSON darf keine `[`/`{...}`-Zeilen als Tags liefern."""
    text = """[
  {"tag": "Nur Eins", "ort_aus_gps": false},
"""
    tags = parse_tags_from_model_text(text)
    assert len(tags) == 1
    assert tags[0].text == "Nur Eins"


def test_test_adapter(tmp_path: Path) -> None:
    img = tmp_path / "foto.jpg"
    img.write_bytes(b"fake")
    settings = Settings(provider="test")
    analyzer = build_analyzer(settings)
    result = analyzer.analyze(
        ImageAnalysisRequest(image_path=img, existing_iptc_tags=["Urlaub"], max_tags=5)
    )
    assert result.ok
    assert any(t.text == "Testbild" for t in result.tags)