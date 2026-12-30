from pathlib import Path

from lazytag.analysis.strata import _system_prompt, _user_text
from lazytag.analysis.types import ImageAnalysisRequest
from lazytag.config import configure_ui_locale, load_language_settings, load_settings
from lazytag.i18n import normalize_language, parse_lang_flag, set_ui_language, tr


def test_normalize_language() -> None:
    assert normalize_language("en_US") == "en"
    assert normalize_language("de") == "de"
    assert normalize_language(None) == "de"


def test_tr_english() -> None:
    set_ui_language("en")
    assert "Review file" in tr("textual.summary.review_file")


def test_parse_lang_flag() -> None:
    argv, lang = parse_lang_flag(["preview", "--lang", "en", "--force"])
    assert lang == "en"
    assert argv == ["preview", "--force"]


def test_language_settings_from_toml(monkeypatch, tmp_path: Path) -> None:
    cfg = tmp_path / "cfg.toml"
    cfg.write_text(
        """
[locale]
language = "en"
[analysis]
tag_language = "en"
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("LAZYTAG_CONFIG", str(cfg))
    monkeypatch.delenv("LAZYTAG_LANGUAGE", raising=False)
    monkeypatch.delenv("LAZYTAG_UI_LANGUAGE", raising=False)
    monkeypatch.delenv("LAZYTAG_TAG_LANGUAGE", raising=False)
    langs = load_language_settings(cwd=tmp_path)
    assert langs.ui == "en"
    assert langs.tag == "en"
    assert load_settings(cwd=tmp_path).tag_language == "en"


def test_english_strata_prompt(tmp_path: Path) -> None:
    img = tmp_path / "x.jpg"
    img.write_bytes(b"x")
    prompt = _system_prompt(5, "en")
    assert "English" in prompt
    user = _user_text(
        ImageAnalysisRequest(image_path=img, existing_iptc_tags=["beach"], max_tags=5),
        "en",
    )
    assert "English" in user
    assert "beach" in user


def test_configure_ui_override(monkeypatch) -> None:
    monkeypatch.delenv("LAZYTAG_UI_LANGUAGE", raising=False)
    configure_ui_locale(override="en")
    assert tr("tui.menu.quit").startswith("q")


def test_cli_lang_survives_second_configure(monkeypatch) -> None:
    """Wie ``lazytag --lang en``: TUI ruft configure_ui_locale() erneut auf."""
    monkeypatch.delenv("LAZYTAG_UI_LANGUAGE", raising=False)
    monkeypatch.delenv("LAZYTAG_TAG_LANGUAGE", raising=False)
    configure_ui_locale(override="en")
    configure_ui_locale()
    assert tr("textual.summary.review_file") == "Review file"
    assert load_settings().tag_language == "en"


def test_main_menu_bindings_on_class() -> None:
    """Regression: dynamische BINDINGS brauchen frische ``_merged_bindings``."""
    from lazytag.main_textual import MainMenuScreen, apply_main_menu_bindings

    configure_ui_locale(override="de")
    apply_main_menu_bindings()
    assert len(MainMenuScreen.BINDINGS) >= 7
    assert MainMenuScreen.BINDINGS[0].key == "1"
    assert "1" in MainMenuScreen._merged_bindings.key_to_bindings