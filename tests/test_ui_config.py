from pathlib import Path

from lazytag.config import load_path_settings, load_ui_settings


def test_ui_default_textual() -> None:
    assert load_ui_settings().main == "textual"


def test_paths_from_toml(monkeypatch, tmp_path: Path) -> None:
    cfg = tmp_path / "lazytag.toml"
    cfg.write_text(
        """
[paths]
foto_verzeichnis = "/tmp/fotos"
pruefdatei = "/tmp/out.json"
""",
        encoding="utf-8",
    )
    monkeypatch.delenv("LAZYTAG_CONFIG", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "empty-xdg"))
    p = load_path_settings(cwd=tmp_path)
    assert p.foto_verzeichnis == Path("/tmp/fotos")
    assert p.pruefdatei == Path("/tmp/out.json")