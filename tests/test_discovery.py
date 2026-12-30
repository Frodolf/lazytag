from pathlib import Path

from lazytag.discovery import iter_jpeg_files


def test_iter_jpeg_files_case_and_nested(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.JpG").write_bytes(b"1")
    (tmp_path / "sub" / "b.jpeg").write_bytes(b"2")
    (tmp_path / "sub" / "c.png").write_bytes(b"3")
    names = sorted(p.name for p in iter_jpeg_files(tmp_path))
    assert names == ["a.JpG", "b.jpeg"]


def test_no_symlink_follow(tmp_path: Path) -> None:
    # JPEG nur hinter einem Verzeichnis-Symlink — nicht direkt unter root.
    hidden = tmp_path.parent / (tmp_path.name + "_outside")
    hidden.mkdir()
    (hidden / "in.jpg").write_bytes(b"1")
    link = tmp_path / "linkdir"
    link.symlink_to(hidden)
    assert list(iter_jpeg_files(tmp_path)) == []