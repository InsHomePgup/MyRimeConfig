#!/usr/bin/env python3
"""把 >=9 字的长词条从 base/ext/tencent 拆到 rime/optional/long-terms.dict.yaml。

用法:
    python3 scripts/split_long_terms.py            # 预览
    python3 scripts/split_long_terms.py --apply    # 执行拆分

默认不挂载：rime/rime_ice.dict.yaml 里的 `# - optional/long-terms` 保持注释，
需要时用 `python3 scripts/deploy.py --long-terms` 或手动取消注释。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictlib import CN_DIR, RIME  # noqa: E402

SOURCES = ("base", "ext", "tencent")
TARGET = RIME / "optional" / "long-terms.dict.yaml"
MIN_LEN = 9


def split(path):
    kept, moved = [], []
    in_body = False
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        if not in_body:
            kept.append(line)
            if line.strip() == "...":
                in_body = True
            continue
        if not line.strip() or line.startswith("#"):
            kept.append(line)
            continue
        word = line.split("\t")[0]
        (moved if len(word) >= MIN_LEN else kept).append(line)
    return kept, moved


def main():
    ap = argparse.ArgumentParser(description="拆出 >=9 字长词条")
    ap.add_argument("--apply", action="store_true", help="写入文件（默认只预览）")
    args = ap.parse_args()

    total_moved = 0
    chunks = {}
    for name in SOURCES:
        path = CN_DIR / f"{name}.dict.yaml"
        kept, moved = split(path)
        chunks[name] = moved
        total_moved += len(moved)
        print(f"{name:10s} 移出 {len(moved):6d} 条，保留 {len(kept):7d} 行")
        if args.apply:
            path.write_text("".join(kept), encoding="utf-8")

    header = [
        "# Rime dictionary",
        "# encoding: utf-8",
        "#",
        "# ------- 长词条（>=9 字，默认不挂载）-------",
        "# 由 scripts/split_long_terms.py 从 base / ext / tencent 拆出：机构全称、法律条文标题等，",
        "# 精确匹配时才会用到。需要时取消 rime_ice.dict.yaml 里 `# - optional/long-terms` 的注释，",
        "# 或用 `python3 scripts/deploy.py --long-terms`。",
        "---",
        "name: long-terms",
        "version: \"2026-12-21\"",
        "sort: by_weight",
        "...",
    ]
    body = "".join("".join(chunks[name]) for name in SOURCES)
    if args.apply:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        TARGET.write_text("\n".join(header) + "\n" + body, encoding="utf-8")
        print(f"写入 {TARGET.relative_to(RIME.parent)}（{total_moved} 条）")
    else:
        print(f"预览：将写入 {TARGET.relative_to(RIME.parent)}，共 {total_moved} 条")


if __name__ == "__main__":
    main()