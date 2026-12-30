from pathlib import Path

import pytest

from lazytag.paths import PathSecurityError, relative_posix_path, resolve_under_root


def test_resolve_under_root_ok(tmp_path: Path) -> None:
    root = tmp_path / "fotos"
    (root / "a").mkdir(parents=True)
    f = root / "a" / "b.jpg"
    f.write_bytes(b"x")
    got = resolve_under_root(root, "a/b.jpg")
    assert got == f.resolve()


def test_resolve_rejects_traversal(tmp_path: Path) -> None:
    root = tmp_path / "fotos"
    root.mkdir()
    with pytest.raises(PathSecurityError):
        resolve_under_root(root, "../etc/passwd")


def test_relative_posix_path(tmp_path: Path) -> None:
    root = tmp_path / "root"
    (root / "x").mkdir(parents=True)
    f = root / "x" / "y.JPG"
    f.write_bytes(b"jpeg")
    assert relative_posix_path(root, f) == "x/y.JPG"