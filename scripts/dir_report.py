"""统计目录内文件按后缀的分布，用来快速判断一个工程里都是什么文件。

用法：
    python scripts/dir_report.py .
    python scripts/dir_report.py . --top 5
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

IGNORE_DIRS = frozenset({".git", ".venv", "venv", "__pycache__", "node_modules", ".ruff_cache"})


def suffix_counts(root: Path) -> Counter[str]:
    """返回 {后缀: 文件数}，无后缀的记为 "(无后缀)"。"""
    counts: Counter[str] = Counter()
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if IGNORE_DIRS.intersection(path.relative_to(root).parts):
            continue
        counts[path.suffix.lower() or "(无后缀)"] += 1
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="统计目录内文件后缀分布")
    parser.add_argument("path", nargs="?", default=".", help="要统计的目录，默认当前目录")
    parser.add_argument("--top", type=int, default=10, help="只显示前 N 类，默认 10")
    args = parser.parse_args()

    root = Path(args.path)
    if not root.is_dir():
        raise SystemExit(f"不是一个目录：{root}")

    counts = suffix_counts(root)
    total = sum(counts.values())
    if total == 0:
        print("目录里没有文件")
        return

    print(f"共 {total} 个文件，{len(counts)} 种后缀\n")
    width = max(len(s) for s in counts)
    for suffix, count in counts.most_common(args.top):
        bar = "#" * max(1, round(count / total * 40))
        print(f"{suffix:<{width}}  {count:>4}  {bar}")


if __name__ == "__main__":
    main()
