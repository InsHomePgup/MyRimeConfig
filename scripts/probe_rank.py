#!/usr/bin/env python3
"""候选排序探针：生成探针码集、导出 top-N 候选、比对两次改动。

用法:
    python3 scripts/probe_rank.py --gen scripts/probe_codes.tsv
    python3 scripts/probe_rank.py --top /tmp/before.tsv --root /tmp/before/rime/cn_dicts
    python3 scripts/probe_rank.py --top /tmp/after.tsv
    python3 scripts/probe_rank.py --diff /tmp/before.tsv /tmp/after.tsv

探针码集按类别分组：
  random-base  均匀抽样的 base 码（代表真实输入，验收门槛 90% 首位不变）
  selfbuilt    auto/modern/brands/dev 自建词所在码（必须仍进首屏）
  shadowed     当前长尾词抢走首位的竞争码（重权的主要目标）
  tailonly     只有长尾词的码（排序不受 base 影响）
"""

import argparse
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictlib import CN_DIR, load_code_weights  # noqa: E402

SELF_DICTS = ("auto", "modern", "brands", "dev")
CATEGORIES = ("random-base", "selfbuilt", "shadowed", "tailonly")


def ranked(entries, depth):
    return sorted(entries, key=lambda e: (-e[1], len(e[0]), e[0]))[:depth]


def build_codes(root=None):
    return load_code_weights("base", "ext", "tencent", root=root)


def gen_probe(path, root=None):
    codes = build_codes(root)
    self_codes = set(load_code_weights(*SELF_DICTS, root=root))
    base_codes = [c for c, v in codes.items() if any(e[2] == "base" for e in v)]
    contest = [c for c in base_codes if any(e[2] != "base" for e in codes[c])]
    shadowed = [c for c in contest
                if max(e[1] for e in codes[c] if e[2] != "base")
                > max(e[1] for e in codes[c] if e[2] == "base")]
    tail_only = [c for c, v in codes.items() if all(e[2] != "base" for e in v)]

    def pick(pool, n):
        return sorted(pool, key=lambda c: hashlib.md5(c.encode()).hexdigest())[:n]

    chosen = []
    for category, pool, n in (
        ("random-base", base_codes, 120),
        ("selfbuilt", sorted(self_codes & set(codes)), 60),
        ("shadowed", shadowed, 60),
        ("tailonly", tail_only, 20),
    ):
        chosen += [(c, category) for c in pick(pool, n)]

    seen, rows = set(), []
    for category in CATEGORIES:            # 按类别分组，组内保持 md5 顺序
        for c, cat in chosen:
            if cat == category and c not in seen:
                seen.add(c)
                rows.append((c, cat))

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        "# 探针码集：scripts/probe_rank.py --gen 生成，勿手改\n# 码\t类别\n"
        + "".join(f"{c}\t{cat}\n" for c, cat in rows),
        encoding="utf-8",
    )
    counts = {cat: sum(1 for _, c in rows if c == cat) for cat in CATEGORIES}
    print(f"生成 {len(rows)} 个探针码 -> {path}")
    print("  " + "，".join(f"{k} {v}" for k, v in counts.items()))


def load_probe(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        rows.append((parts[0], parts[1] if len(parts) > 1 else "unknown"))
    return rows


def dump_top(probe_path, out_path, depth=5, root=None):
    codes = build_codes(root)
    lines = ["# code\tcategory\trank\tword\tweight\tsource"]
    missing = 0
    for code, cat in load_probe(probe_path):
        entries = codes.get(code)
        if not entries:
            missing += 1
            continue
        for i, (word, weight, src) in enumerate(ranked(entries, depth), 1):
            lines.append(f"{code}\t{cat}\t{i}\t{word}\t{weight}\t{src}")
    Path(out_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"导出 {len(lines)-1} 行 -> {out_path}（缺码 {missing}）")


def read_top(path):
    data = defaultdict(list)
    meta = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        code, cat, rank, word, weight, src = line.split("\t")
        meta[code] = cat
        data[code].append((int(rank), word, int(weight), src))
    for v in data.values():
        v.sort()
    return data, meta


def diff(before_path, after_path):
    before, meta = read_top(before_path)
    after, _ = read_top(after_path)
    stats = defaultdict(lambda: defaultdict(int))
    samples = []
    for code in sorted(set(before) & set(after)):
        cat = meta[code]
        b, a = before[code][0], after[code][0]
        if b[1] == a[1]:
            stats[cat]["same"] += 1
            continue
        stats[cat]["changed"] += 1
        if b[3] != "base" and a[3] == "base":
            stats[cat]["improved"] += 1
        elif b[3] == "base" and a[3] != "base":
            stats[cat]["worsened"] += 1
        if len(samples) < 8:
            samples.append(f"  [{cat}] {code}: {b[1]}({b[3]},{b[2]}) -> {a[1]}({a[3]},{a[2]})")

    print(f"{'类别':12s} {'码数':>5s} {'首位不变':>8s} {'变化':>5s} {'改善':>5s} {'恶化':>5s} {'不变率':>7s}")
    tot = defaultdict(int)
    for cat in CATEGORIES + ("unknown",):
        s = stats.get(cat)
        if not s:
            continue
        n = s["same"] + s["changed"]
        print(f"{cat:12s} {n:5d} {s['same']:8d} {s['changed']:5d} {s['improved']:5d} "
              f"{s['worsened']:5d} {s['same']*100/n:6.2f}%")
        for k, v in s.items():
            tot[k] += v
    n = tot["same"] + tot["changed"]
    print(f"{'合计':12s} {n:5d} {tot['same']:8d} {tot['changed']:5d} {tot['improved']:5d} "
          f"{tot['worsened']:5d} {tot['same']*100/n:6.2f}%")
    if samples:
        print("样例:")
        print("\n".join(samples))

    ok = tot["worsened"] == 0
    rnd = stats.get("random-base", {})
    rnd_n = rnd.get("same", 0) + rnd.get("changed", 0)
    rnd_rate = rnd.get("same", 0) * 100 / rnd_n if rnd_n else 100.0
    print(f"验收: 恶化 {tot['worsened']}（要求 0）；random-base 首位不变 {rnd_rate:.2f}%（要求 ≥90%）")
    return 0 if ok and rnd_rate >= 90 else 2


def main():
    ap = argparse.ArgumentParser(description="候选排序探针")
    ap.add_argument("--gen", metavar="PATH", help="生成探针码集")
    ap.add_argument("--top", metavar="PATH", help="导出当前 top-N 到 PATH")
    ap.add_argument("--diff", nargs=2, metavar=("BEFORE", "AFTER"), help="比对两次导出")
    ap.add_argument("--probe", default="scripts/probe_codes.tsv", help="探针码集路径")
    ap.add_argument("--root", help="词典目录（默认 rime/cn_dicts；可指向改动前快照）")
    ap.add_argument("--depth", type=int, default=5, help="导出深度（默认 5）")
    args = ap.parse_args()

    if args.gen:
        gen_probe(args.gen, args.root)
    elif args.top:
        dump_top(args.probe, args.top, args.depth, args.root)
    elif args.diff:
        sys.exit(diff(*args.diff))
    else:
        ap.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()