#!/usr/bin/env python3
"""校验 MyRimeConfig 词库质量与约束（仅依赖 Python 标准库）。

检查项：
1. 自建中文词库（auto / modern / brands / dev / invest）只含纯汉字词（>=2 字），
   音节均在 8105.dict.yaml 合法音节集内，文件内无重复词条。
2. auto / modern / brands / dev 中每条词权重 >= base.dict.yaml 原权重（不会压低高频词）。
3. en_dicts/en_full.dict.yaml 与 en_dicts/en.dict.yaml、en_dicts/en_ext.dict.yaml
   大小写不敏感零重叠，仅含纯英文字母（>=3），权重为正整数。
4. en_dicts/cn_en_double_pinyin.txt 格式合法（两列 Tab 分隔，# 此行之后无注释）。
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictlib import CN_DIR as LIB_CN_DIR, CharTable, dict_fields, has_pinyin  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
CN_DIR = REPO / "rime" / "cn_dicts"
EN_DIR = REPO / "rime" / "en_dicts"

STRICT_PURE_CJK_DICTS = ("auto.dict.yaml", "modern.dict.yaml", "brands.dict.yaml", "dev.dict.yaml")
WEIGHTED_CHECK_DICTS = ("auto.dict.yaml", "modern.dict.yaml", "brands.dict.yaml", "dev.dict.yaml")


def iter_dict_body(path: Path):
    in_body = False
    with path.open("r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.rstrip("\r\n")
            if not in_body:
                if line.strip() == "...":
                    in_body = True
                continue
            if not line or line.startswith("#"):
                continue
            yield lineno, line


def load_8105_syllables() -> set:
    syls = set()
    for _, line in iter_dict_body(CN_DIR / "8105.dict.yaml"):
        parts = line.split("\t")
        if len(parts) >= 2:
            syls.add(parts[1].strip())
    return syls


def load_base_weights() -> dict:
    weights = {}
    for _, line in iter_dict_body(CN_DIR / "base.dict.yaml"):
        parts = line.split("\t")
        w = parts[0]
        if len(parts) >= 3 and parts[2].strip().isdigit():
            wt = int(parts[2].strip())
            if wt > weights.get(w, 0):
                weights[w] = wt
    return weights


def check_cn_dicts(errors: list, stats: list):
    valid_syls = load_8105_syllables()
    base_weights = load_base_weights()
    total_cn_files = sorted(CN_DIR.glob("*.dict.yaml"))
    total_cn_bytes = sum(p.stat().st_size for p in total_cn_files)

    for name in STRICT_PURE_CJK_DICTS:
        path = CN_DIR / name
        if not path.exists():
            errors.append(f"缺少词典文件: {path}")
            continue
        seen = set()
        count = 0
        for lineno, line in iter_dict_body(path):
            parts = line.split("\t")
            word = parts[0]
            if not re.fullmatch(r"[\u4e00-\u9fff]{2,}", word):
                errors.append(f"{name}:{lineno} 非纯汉字或单字词: {word!r}")
            if word in seen:
                errors.append(f"{name}:{lineno} 文件内重复词条: {word!r}")
            seen.add(word)
            if len(parts) < 2 or not parts[1].strip():
                errors.append(f"{name}:{lineno} 缺少拼音: {word!r}")
            else:
                for syl in parts[1].strip().split():
                    if syl not in valid_syls:
                        errors.append(f"{name}:{lineno} 非法音节 {syl!r} ({word})")
            if name in WEIGHTED_CHECK_DICTS:
                if len(parts) < 3 or not parts[2].strip().isdigit():
                    errors.append(f"{name}:{lineno} 缺少正整数权重: {word!r}")
                else:
                    wt = int(parts[2].strip())
                    bw = base_weights.get(word, 0)
                    if wt < bw:
                        errors.append(f"{name}:{lineno} 权重低于 base ({wt} < {bw}): {word!r}")
            count += 1
        stats.append(f"  cn_dicts/{name:20s} {count:7d} 条  ({path.stat().st_size / 1024:.1f} KB)")

    stats.append(f"  cn_dicts 合计文件数: {len(total_cn_files)}, 总大小: {total_cn_bytes / (1024 * 1024):.2f} MB")


def check_en_dicts(errors: list, stats: list):
    tier1_ci = set()
    for name in ("en_ext.dict.yaml", "en.dict.yaml"):
        path = EN_DIR / name
        if not path.exists():
            errors.append(f"缺少词典文件: {path}")
            continue
        count = 0
        for _, line in iter_dict_body(path):
            parts = line.split("\t")
            w = parts[0]
            c = parts[1] if len(parts) >= 2 else w
            tier1_ci.add(w.lower())
            tier1_ci.add(c.lower())
            count += 1
        stats.append(f"  en_dicts/{name:20s} {count:7d} 条  ({path.stat().st_size / 1024:.1f} KB)")

    full_path = EN_DIR / "en_full.dict.yaml"
    if not full_path.exists():
        errors.append(f"缺少词典文件: {full_path}")
    else:
        seen_full = set()
        count = 0
        for lineno, line in iter_dict_body(full_path):
            parts = line.split("\t")
            if len(parts) != 3:
                errors.append(f"en_full.dict.yaml:{lineno} 字段数不为 3: {line!r}")
                continue
            w, c, wt_s = parts
            if w != c or not re.fullmatch(r"[a-zA-Z]{3,32}", w):
                errors.append(f"en_full.dict.yaml:{lineno} 非法词条: {w!r}")
            wl = w.lower()
            if wl in tier1_ci:
                errors.append(f"en_full.dict.yaml:{lineno} 与 Tier 1 (en/en_ext) 重复: {w!r}")
            if wl in seen_full:
                errors.append(f"en_full.dict.yaml:{lineno} 文件内重复: {w!r}")
            seen_full.add(wl)
            if not wt_s.isdigit() or int(wt_s) <= 0:
                errors.append(f"en_full.dict.yaml:{lineno} 非法权重: {wt_s!r}")
            count += 1
        stats.append(f"  en_dicts/{'en_full.dict.yaml':20s} {count:7d} 条  ({full_path.stat().st_size / (1024 * 1024):.2f} MB)")

    cn_en_path = EN_DIR / "cn_en_double_pinyin.txt"
    if not cn_en_path.exists():
        errors.append(f"缺少文件: {cn_en_path}")
    else:
        seen_header_end = False
        count = 0
        with cn_en_path.open("r", encoding="utf-8") as f:
            for lineno, raw in enumerate(f, 1):
                line = raw.rstrip("\r\n")
                if not seen_header_end:
                    if "此行之后不能写注释" in line:
                        seen_header_end = True
                    continue
                if not line:
                    errors.append(f"cn_en_double_pinyin.txt:{lineno} 空行")
                    continue
                if line.startswith("#"):
                    errors.append(f"cn_en_double_pinyin.txt:{lineno} 表体中存在注释")
                    continue
                parts = line.split("\t")
                if len(parts) != 2 or not parts[0] or not parts[1]:
                    errors.append(f"cn_en_double_pinyin.txt:{lineno} 格式错误: {line!r}")
                count += 1
        stats.append(f"  en_dicts/{'cn_en_double_pinyin.txt':25s} {count:5d} 条")


def check_invariants(errors: list, stats: list):
    """优化方案（docs/dict-optimization-plan.md P4）锁死的四类不变量。"""
    table = CharTable(LIB_CN_DIR / "8105.dict.yaml")

    # 1) 长尾库不得是单一恒定权重
    for name in ("ext", "tencent"):
        weights = {int(p[-1]) for _, p in dict_fields(LIB_CN_DIR / f"{name}.dict.yaml") if p[-1].isdigit()}
        if len(weights) == 1:
            errors.append(f"{name}.dict.yaml 权重恒为 {weights.pop()}，应为分级权重（P1a 规则 9/5/1）")

    # 2) >=9 字词条不得留在默认挂载的三库里
    long_home = LIB_CN_DIR.parent / "optional" / "long-terms.dict.yaml"
    stray = 0
    for name in ("base", "ext", "tencent"):
        stray += sum(1 for _, p in dict_fields(LIB_CN_DIR / f"{name}.dict.yaml") if len(p[0]) >= 9)
    if stray and long_home.exists():
        errors.append(f"仍有 {stray} 条 >=9 字词条在 base/ext/tencent，应移到 optional/long-terms.dict.yaml")
    stats.append(f"  >=9 字词条（默认挂载）: {stray}；可选包: {'有' if long_home.exists() else '无'}")

    # 3) 跨库重复必须为 0
    owner = {}
    dups = 0
    for name in ("base", "ext", "tencent"):
        for _, p in dict_fields(LIB_CN_DIR / f"{name}.dict.yaml"):
            word = p[0]
            if word in owner and owner[word] != name:
                dups += 1
            owner[word] = name
    if dups:
        errors.append(f"base/ext/tencent 跨库重复 {dups} 条")
    stats.append(f"  跨库重复: {dups}")

    # 4) cn_en 编码必须能由 8105 字表 + 自然码映射生成（多音字/数字词条跳过）
    cn_en = EN_DIR / "cn_en_double_pinyin.txt"
    if cn_en.exists():
        checked = failed = skipped = 0
        in_body = False
        for lineno, raw in enumerate(cn_en.read_text(encoding="utf-8").splitlines(), 1):
            if not in_body:
                if "此行之后不能写注释" in raw:
                    in_body = True
                continue
            if not raw:
                continue
            parts = raw.split("\t")
            if len(parts) != 2:
                continue
            word, code = parts
            unknown = [ch for ch in word if ch not in table.chars and ch not in table.drop and not ch.isascii()]
            if unknown or any(ch in table.polyphonic for ch in word) or any(ch.isdigit() for ch in word):
                skipped += 1
                continue
            codes = table.codes(word)
            checked += 1
            if not codes or code.lower() not in {c.lower() for c in codes}:
                failed += 1
                if failed <= 5:
                    errors.append(f"cn_en_double_pinyin.txt:{lineno} 编码无法生成: {word} -> {code}")
        if failed:
            errors.append(f"cn_en 编码校验失败 {failed}/{checked} 条")
        stats.append(f"  cn_en 编码可复现: {checked - failed}/{checked}（跳过多音/数字 {skipped}）")

    # 5) 无拼音列的词条，字必须在 8105 字表内（否则 Rime 无法注音）
    for name in ("others", "web-slang", "invest"):
        bad = sum(
            1 for _, p in dict_fields(LIB_CN_DIR / f"{name}.dict.yaml")
            if not has_pinyin(p) and any(ch not in table.chars for ch in p[0])
        )
        if bad:
            errors.append(f"{name}.dict.yaml 有 {bad} 条词含 8105 外字符且无拼音，Rime 无法注音")


def main():
    errors = []
    stats = []
    check_cn_dicts(errors, stats)
    check_en_dicts(errors, stats)
    check_invariants(errors, stats)

    print("=== 词库统计 ===")
    for s in stats:
        print(s)

    if errors:
        print(f"\n!!! 发现 {len(errors)} 个错误（前 20 条）:")
        for e in errors[:20]:
            print("  -", e)
        sys.exit(1)

    print("\nOK: 所有词库校验通过")


if __name__ == "__main__":
    main()
