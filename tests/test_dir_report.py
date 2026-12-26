"""工具脚本的最小测试。"""

from __future__ import annotations

from pathlib import Path

from scripts.dir_report import suffix_counts


def test_suffix_counts(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("print(1)", encoding="utf-8")
    (tmp_path / "b.py").write_text("print(2)", encoding="utf-8")
    (tmp_path / "c.md").write_text("# hi", encoding="utf-8")
    (tmp_path / "Makefile").write_text("all:", encoding="utf-8")

    counts = suffix_counts(tmp_path)
    assert counts[".py"] == 2
    assert counts[".md"] == 1
    assert counts["(无后缀)"] == 1
