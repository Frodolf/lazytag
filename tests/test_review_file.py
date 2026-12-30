import json
from pathlib import Path

from lazytag.review_file import (
    Pruefdatei,
    TagHerkunft,
    TagVorschlag,
    load_pruefdatei,
    save_pruefdatei,
)


def test_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "v.json"
    data = Pruefdatei(
        version=1,
        wurzelverzeichnis=str(tmp_path),
        analyse_fingerabdruck="abc",
        bilder=[],
    )
    save_pruefdatei(p, data)
    loaded = load_pruefdatei(p)
    assert loaded.analyse_fingerabdruck == "abc"
    raw = json.loads(p.read_text(encoding="utf-8"))
    assert raw["wurzelverzeichnis"] == str(tmp_path)


def test_tag_defaults_freigegeben() -> None:
    assert TagVorschlag(tag="Meer").freigegeben is True
    gps = TagVorschlag.from_dict(
        {"tag": "Berlin", "herkunft": TagHerkunft.LLM_GPS.value},
    )
    assert gps.freigegeben is False
    explicit = TagVorschlag.from_dict(
        {"tag": "Berlin", "herkunft": TagHerkunft.LLM_GPS.value, "freigegeben": True},
    )
    assert explicit.freigegeben is True