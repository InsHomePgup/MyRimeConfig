#!/usr/bin/env python3
"""删除无拼音列、且含 8105 字表之外字符的词条（Rime 无法自动注音，静默失效）。

用法:
    python3 scripts/clean_unannotatable.py            # 预览
    python3 scripts/clean_unannotatable.py --apply    # 删除
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictlib import CN_DIR, CharTable, has_pinyin  # noqa: E402

TARGETS = ("others", "web-slang", "invest")


def main():
    ap = argparse.ArgumentParser(description="清理无法注音的词条")
    ap.add_argument("--apply", action="store_true", help="写入文件（默认只预览）")
    args = ap.parse_args()

    table = CharTable()
    total = 0
    for name in TARGETS:
        path = CN_DIR / f"{name}.dict.yaml"
        kept, dropped = [], []
        in_body = False
        for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
            if not in_body:
                kept.append(line)
                if line.strip() == "...":
                    in_body = True
                continue
            stripped = line.rstrip("\r\n")
            if not stripped or stripped.startswith("#"):
                kept.append(line)
                continue
            parts = stripped.split("\t")
            if not has_pinyin(parts) and any(ch not in table.chars for ch in parts[0]):
                dropped.append(parts[0])
            else:
                kept.append(line)
        total += len(dropped)
        print(f"{name:10s} 删除 {len(dropped):3d} 条" + (f"：{'、'.join(dropped[:6])}…" if dropped else ""))
        if args.apply and dropped:
            path.write_text("".join(kept), encoding="utf-8")
    print(f"合计 {total} 条" + ("（已写入）" if args.apply else "（预览，未写入）"))


if __name__ == "__main__":
    main()