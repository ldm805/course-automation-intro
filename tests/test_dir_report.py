"""工具脚本的最小测试。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from scripts.dir_report import main, suffix_counts


def test_suffix_counts(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("print(1)", encoding="utf-8")
    (tmp_path / "b.py").write_text("print(2)", encoding="utf-8")
    (tmp_path / "c.md").write_text("# hi", encoding="utf-8")
    (tmp_path / "Makefile").write_text("all:", encoding="utf-8")
    nested = tmp_path / ".git"
    nested.mkdir()
    (nested / "config").write_text("x", encoding="utf-8")

    counts = suffix_counts(tmp_path)
    assert counts[".py"] == 2
    assert counts[".md"] == 1
    assert counts["(无后缀)"] == 1


def test_suffix_counts_ignores_only_dirs_below_root(tmp_path: Path) -> None:
    project = tmp_path / ".venv" / "project"
    project.mkdir(parents=True)
    (project / "main.py").write_text("x", encoding="utf-8")
    nested = project / "node_modules"
    nested.mkdir()
    (nested / "dep.js").write_text("x", encoding="utf-8")

    counts = suffix_counts(project)
    assert counts[".py"] == 1
    assert counts[".js"] == 0


def test_main_prints_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    (tmp_path / "a.py").write_text("x", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["dir_report.py", str(tmp_path), "--top", "2"])
    main()
    out = capsys.readouterr().out
    assert "共 1 个文件" in out
    assert ".py" in out


def test_main_handles_empty_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(sys, "argv", ["dir_report.py", str(tmp_path)])
    main()
    assert "没有文件" in capsys.readouterr().out


def test_main_rejects_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "a.txt"
    target.write_text("x", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["dir_report.py", str(target)])
    with pytest.raises(SystemExit):
        main()
