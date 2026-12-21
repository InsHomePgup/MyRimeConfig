#!/usr/bin/env python3
"""输出词库现状报告：规模、权重、字长、跨库重复、失效词条、英文双层重叠。

用法:
    python3 scripts/dict_report.py [--json]

只读，不修改任何文件。口径见 docs/dict-inventory.md 与 docs/dict-optimization-plan.md。
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictlib import CN_DIR, EN_DIR, CharTable, dict_fields, iter_dict_body  # noqa: E402

CN_FILES = (
    "8105", "auto", "modern", "brands", "dev", "base", "ext", "tencent",
    "others", "web-slang", "invest", "c_finance", "c_stock",
)
EN_FILES = ("en", "en_ext", "en_full")


def scan_cn(table):
    rows = {}
    for name in CN_FILES:
        path = CN_DIR / f"{name}.dict.yaml"
        entries = list(dict_fields(path))
        weights = [int(p[-1]) for _, p in entries if p[-1].isdigit()]
        lens = Counter(len(p[0]) for _, p in entries)
        rows[name] = {
            "entries": len(entries),
            "bytes": path.stat().st_size,
            "weights": weights,
            "weights_missing": len(entries) - len(weights),
            "len2": lens[2], "len3": lens[3], "len4": lens[4],
            "len_ge5": sum(v for k, v in lens.items() if k >= 5),
            "len_ge9": sum(v for k, v in lens.items() if k >= 9),
            "unannotatable": sum(
                1 for _, p in entries
                if len(p) < 3 and any(c not in table.chars for c in p[0])
            ),
        }
    return rows


def cross_duplicates():
    owner = defaultdict(set)
    for name in ("base", "ext", "tencent"):
        for _, parts in dict_fields(CN_DIR / f"{name}.dict.yaml"):
            owner[parts[0]].add(name)
    pairs = Counter()
    for names in owner.values():
        if len(names) > 1:
            for a in names:
                for b in names:
                    if a < b:
                        pairs[(a, b)] += 1
    return dict(pairs)


def scan_en():
    tier1 = []
    for name in ("en", "en_ext"):
        tier1 += [(parts[0], parts[-1]) for _, parts in dict_fields(EN_DIR / f"{name}.dict.yaml")]
    full = [(parts[0], parts[-1]) for _, parts in dict_fields(EN_DIR / "en_full.dict.yaml")]
    t1_ci = {w.lower() for w, _ in tier1}
    overlap = sum(1 for w, _ in full if w.lower() in t1_ci)
    return {
        "en_entries": len(set(w for w, _ in tier1)),
        "en_ci": len(t1_ci),
        "full_entries": len(full),
        "full_overlap_ci": overlap,
        "all_ci": len(t1_ci | {w.lower() for w, _ in full}),
        "full_weights": [int(w) for _, w in full if w.isdigit()],
    }


def main():
    ap = argparse.ArgumentParser(description="词库现状报告")
    ap.add_argument("--json", action="store_true", help="输出 JSON 便于脚本消费")
    args = ap.parse_args()

    table = CharTable()
    cn = scan_cn(table)
    en = scan_en()
    dup = cross_duplicates()

    lines = []
    lines.append("=== 中文词库 ===")
    lines.append(f"{'文件':12s} {'条目':>8s} {'体积KB':>8s} {'权重范围':>16s} {'≥9字':>6s} {'失效':>4s}")
    for name, r in cn.items():
        w = r["weights"]
        rng = f"{min(w)}..{max(w)}" if w else f"无({r['weights_missing']})"
        lines.append(
            f"{name:12s} {r['entries']:8d} {r['bytes']/1024:8.1f} {rng:>16s} "
            f"{r['len_ge9']:6d} {r['unannotatable']:4d}"
        )
    total_entries = sum(r["entries"] for r in cn.values())
    total_bytes = sum(r["bytes"] for r in cn.values())
    unique_words = len({p[0] for name in CN_FILES for _, p in dict_fields(CN_DIR / f"{name}.dict.yaml")})
    lines.append(
        f"合计: {total_entries} 行 / {unique_words} 唯一词 / {total_bytes/1048576:.2f} MB / "
        f"重复行 {total_entries - unique_words}"
    )

    constant = [n for n, r in cn.items() if r["weights"] and len(set(r["weights"])) == 1]
    low = sum(1 for n in ("base",) for w in cn[n]["weights"] if w < 10)
    lines.append("")
    lines.append("=== 权重健康度 ===")
    lines.append(f"恒权重文件: {', '.join(constant) if constant else '无'}")
    lines.append(f"base 权重<10: {low} 行")
    for name in ("ext", "tencent"):
        w = cn[name]["weights"]
        dist = Counter(w)
        lines.append(f"{name} 权重分布: {dict(sorted(dist.items()))}")

    lines.append("")
    lines.append("=== 跨库重复 ===")
    lines.append(f"base∩ext={dup.get(('base','ext'),0)} base∩tencent={dup.get(('base','tencent'),0)} "
                 f"ext∩tencent={dup.get(('ext','tencent'),0)}")

    lines.append("")
    lines.append("=== 英文双层 ===")
    fw = en["full_weights"]
    lines.append(f"Tier1 en+en_ext: {en['en_entries']} 条（大小写不敏感 {en['en_ci']}）")
    lines.append(f"Tier2 en_full: {en['full_entries']} 条，权重 {min(fw)}..{max(fw)}，"
                 f"并列最多的权重量级 p50={sorted(fw)[len(fw)//2]}")
    lines.append(f"零重叠校验: en_full∩Tier1 = {en['full_overlap_ci']}（必须为 0）；三库唯一样 = {en['all_ci']}")

    lines.append("")
    lines.append("=== 长尾与 base 的竞争 ===")
    lines.append("（probe_rank.py 提供逐码明细；此处只给总量）")

    if args.json:
        payload = {
            "cn": {k: {kk: vv for kk, vv in v.items() if kk != "weights"} for k, v in cn.items()},
            "en": {k: v for k, v in en.items() if k != "full_weights"},
            "cross_duplicates": {f"{a}∩{b}": n for (a, b), n in dup.items()},
            "constant_weight_files": constant,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("\n".join(lines))


if __name__ == "__main__":
    main()