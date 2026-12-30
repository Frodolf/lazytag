from pathlib import Path

from lazytag.config import load_settings


def test_load_settings_from_toml_file(monkeypatch, tmp_path: Path) -> None:
    cfg = tmp_path / "custom.toml"
    cfg.write_text(
        """
[analysis]
provider = "test"
base_url = "http://127.0.0.1:9999/v1"
model = "demo-model"
max_tags = 5
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("LAZYTAG_CONFIG", str(cfg))
    monkeypatch.delenv("LAZYTAG_PROVIDER", raising=False)
    s = load_settings(cwd=tmp_path)
    assert s.provider == "test"
    assert s.strata_base_url == "http://127.0.0.1:9999/v1"
    assert s.strata_model == "demo-model"
    assert s.max_tags_per_image == 5


def test_env_overrides_toml(monkeypatch, tmp_path: Path) -> None:
    cfg = tmp_path / "custom.toml"
    cfg.write_text('[analysis]\nprovider = "test"\n', encoding="utf-8")
    monkeypatch.setenv("LAZYTAG_CONFIG", str(cfg))
    monkeypatch.setenv("LAZYTAG_PROVIDER", "strata")
    assert load_settings(cwd=tmp_path).provider == "strata"


def test_local_lazytag_toml_overrides_xdg(monkeypatch, tmp_path: Path) -> None:
    xdg = tmp_path / "xdg"
    xdg.mkdir()
    (xdg / "lazytag").mkdir()
    (xdg / "lazytag" / "config.toml").write_text(
        '[analysis]\nprovider = "test"\n', encoding="utf-8"
    )
    (tmp_path / "lazytag.toml").write_text('[analysis]\nprovider = "strata"\n', encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg))
    monkeypatch.delenv("LAZYTAG_CONFIG", raising=False)
    monkeypatch.delenv("LAZYTAG_PROVIDER", raising=False)
    assert load_settings(cwd=tmp_path).provider == "strata"