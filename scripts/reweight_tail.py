#!/usr/bin/env python3
"""按词长重权长尾词库（ext / tencent），让同码竞争时让位给 base 的真实词。

用法:
    python3 scripts/reweight_tail.py            # 预览（不改文件）
    python3 scripts/reweight_tail.py --apply     # 写入
    python3 scripts/reweight_tail.py --check     # 校验是否已按规则重权
    python3 scripts/reweight_tail.py --apply --wordfreq   # 可选：按词频在包络内细分

规则（P1a）: 3 字 9 / 4 字 5 / >=5 字 1
规则（P1b）: 3 字 4-9 / 4 字 3-5 / >=5 字 1-2，按 wordfreq 汉语词频分位数细分。
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictlib import CN_DIR  # noqa: E402

TARGETS = ("ext", "tencent")
ENVELOPE = {3: (4, 9), 4: (3, 5)}


def base_weight(length):
    return {3: 9, 4: 5}.get(length, 1)


def envelope(length):
    return ENVELOPE.get(length, (1, 2))


def rewrite(path, apply, wordfreq):
    text = path.read_text(encoding="utf-8").splitlines(keepends=True)
    out = []
    changed = 0
    in_body = False
    before, after = Counter(), Counter()
    freq = None
    if wordfreq:
        from wordfreq import zipf_frequency

        freq = zipf_frequency

    for line in text:
        stripped = line.rstrip("\r\n")
        if not in_body:
            out.append(line)
            if stripped == "...":
                in_body = True
            continue
        if not stripped or stripped.startswith("#"):
            out.append(line)
            continue
        parts = stripped.split("\t")
        word = parts[0]
        if len(parts) < 2 or not parts[-1].isdigit():
            out.append(line)
            continue
        old = int(parts[-1])
        before[old] += 1
        if freq is None:
            new = base_weight(len(word))
        else:
            lo, hi = envelope(len(word))
            z = freq(word, "zh")
            # zipf 3.0~7.0 映射到包络；未登录词（z=0）取下限
            pct = 0.0 if z <= 0 else min(1.0, max(0.0, (z - 3.0) / 4.0))
            new = lo + round((hi - lo) * pct)
        after[new] += 1
        if new != old:
            changed += 1
            parts[-1] = str(new)
            out.append("\t".join(parts) + ("\r\n" if line.endswith("\r\n") else "\n"))
        else:
            out.append(line)

    print(f"{path.name}: 权重变化 {changed} 行")
    print(f"  前: {dict(sorted(before.items()))}")
    print(f"  后: {dict(sorted(after.items()))}")
    if apply:
        path.write_text("".join(out), encoding="utf-8")
        print("  已写入")
    return changed


def check(path):
    bad = 0
    in_body = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if not in_body:
            if line.strip() == "...":
                in_body = True
            continue
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 2 or not parts[-1].isdigit():
            continue
        if int(parts[-1]) != base_weight(len(parts[0])):
            bad += 1
    print(f"{path.name}: 不符合 9/5/1 规则 {bad} 行")
    return bad


def main():
    ap = argparse.ArgumentParser(description="长尾词库按词长重权")
    ap.add_argument("--apply", action="store_true", help="写入文件（默认只预览）")
    ap.add_argument("--check", action="store_true", help="校验当前权重是否符合规则")
    ap.add_argument("--wordfreq", action="store_true", help="按 wordfreq 词频在包络内细分（可选）")
    args = ap.parse_args()

    if args.wordfreq:
        try:
            import wordfreq  # noqa: F401
        except ImportError:
            sys.exit("!!! 未安装 wordfreq（pip install wordfreq），或去掉 --wordfreq")

    if args.check:
        bad = sum(check(CN_DIR / f"{name}.dict.yaml") for name in TARGETS)
        sys.exit(0 if bad == 0 else 1)

    for name in TARGETS:
        rewrite(CN_DIR / f"{name}.dict.yaml", args.apply, args.wordfreq)


if __name__ == "__main__":
    main()