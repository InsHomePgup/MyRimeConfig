#!/usr/bin/env python3
"""词库脚本共用工具：字典解析、8105 字表、自然码双拼编码。

仅依赖 Python 标准库；被 dict_report.py / probe_rank.py / reweight_tail.py /
split_long_terms.py / validate_dicts.py 复用。
"""

import itertools
import re
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RIME = REPO / "rime"
CN_DIR = RIME / "cn_dicts"
EN_DIR = RIME / "en_dicts"

# 自然码双拼：声母/韵母 -> 键位（与 double_pinyin.schema.yaml 的 speller/algebra 一致）
ALGEBRA = (
    r"derive/^([jqxy])u$/$1v/",
    r"derive/^([aoe])([ioun])$/$1$1$2/",
    r"xform/^([aoe])(ng)?$/$1$1$2/",
    r"xform/iu$/Ⓠ/",
    r"xform/[iu]a$/Ⓦ/",
    r"xform/[uv]an$/Ⓡ/",
    r"xform/[uv]e$/Ⓣ/",
    r"xform/ing$|uai$/Ⓨ/",
    r"xform/^sh/Ⓤ/",
    r"xform/^ch/Ⓘ/",
    r"xform/^zh/Ⓥ/",
    r"xform/uo$/Ⓞ/",
    r"xform/[uv]n$/Ⓟ/",
    r"xform/(.)i?ong$/$1Ⓢ/",
    r"xform/[iu]ang$/Ⓓ/",
    r"xform/(.)en$/$1Ⓕ/",
    r"xform/(.)eng$/$1Ⓖ/",
    r"xform/(.)ang$/$1Ⓗ/",
    r"xform/ian$/Ⓜ/",
    r"xform/(.)an$/$1Ⓙ/",
    r"xform/iao$/Ⓒ/",
    r"xform/(.)ao$/$1Ⓚ/",
    r"xform/(.)ai$/$1Ⓛ/",
    r"xform/(.)ei$/$1Ⓩ/",
    r"xform/ie$/Ⓧ/",
    r"xform/ui$/Ⓥ/",
    r"xform/(.)ou$/$1Ⓑ/",
    r"xform/in$/Ⓝ/",
)
XLIT = dict(zip("ⓆⓌⓇⓉⓎⓊⒾⓄⓅⓈⒹⒻⒼⒽⓂⒿⒸⓀⓁⓏⓍⓋⒷⓃ", "qwrtyuiopsdfghmjcklzxvbn"))


def _compile(rule):
    kind, pat, rep = rule.split("/")[:3]
    return kind, re.compile(pat), re.sub(r"\$(\d)", r"\\\1", rep)


_COMPILED = tuple(_compile(r) for r in ALGEBRA)


def natural_variants(syllable):
    """一个拼音音节的全部自然码写法（derive 规则会产生多个）。"""
    outs = {syllable}
    for kind, pat, rep in _COMPILED:
        nxt = set()
        for s in outs:
            hit = pat.search(s)
            if kind == "derive":
                nxt.add(s)
                if hit:
                    nxt.add(pat.sub(rep, s))
            else:
                nxt.add(pat.sub(rep, s) if hit else s)
        outs = nxt
    return {"".join(XLIT.get(c, c) for c in s) for s in outs}


def iter_dict_body(path):
    """逐行产出词典正文（跳过 `...` 之前的内容、注释与空行），(lineno, line)。"""
    in_body = False
    with Path(path).open("r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.rstrip("\r\n")
            if not in_body:
                if line.strip() == "...":
                    in_body = True
                continue
            if not line or line.startswith("#"):
                continue
            yield lineno, line


def dict_fields(path):
    for lineno, line in iter_dict_body(path):
        yield lineno, line.split("\t")


class CharTable:
    """8105 字表：合法音节、字的最新读音、多音字集合。"""

    def __init__(self, path=None, drop="·.-"):
        path = path or CN_DIR / "8105.dict.yaml"
        self.chars = set()
        self.syllables = set()
        self.readings = defaultdict(list)
        for _, parts in dict_fields(path):
            ch = parts[0]
            self.chars.add(ch)
            if len(parts) >= 2 and parts[1].strip():
                self.syllables.add(parts[1].strip())
                weight = int(parts[-1]) if parts[-1].isdigit() else 0
                self.readings[ch].append((parts[1].strip(), weight))
        self.best = {c: max(v, key=lambda t: t[1])[0] for c, v in self.readings.items()}
        self.polyphonic = {c for c, v in self.readings.items() if len({s for s, _ in v}) > 1}
        self.drop = drop

    def code_of(self, ch):
        """单个字的主编码：取最短、字典序最小的自然码写法。"""
        return sorted(natural_variants(self.best[ch]), key=lambda s: (len(s), s))[0]

    def codes(self, word):
        """词的候选自然码编码集合；含无法注音的字时返回空集。"""
        parts = []
        for ch in word:
            if ch in self.drop:
                continue
            if ch in self.best:
                parts.append(natural_variants(self.best[ch]))
            elif ch.isascii():
                parts.append({ch})
            else:
                return set()
        if not parts:
            return set()
        return {"".join(t) for t in itertools.product(*parts)}


def has_pinyin(parts):
    """判断词典行是否有拼音列：3 列一定有；2 列时第二列不是纯数字才是拼音。"""
    return len(parts) >= 3 or (len(parts) == 2 and not parts[1].isdigit())


def load_code_weights(*dict_names, want_weights=True, root=None):
    """按拼音列建 码 -> [(词, 权重, 来源)]；无拼音列的库用 8105 自动注音。

    root 可指向另一份 cn_dicts 快照（例如从 git 取出的改动前版本）。
    """
    root = Path(root) if root else CN_DIR
    table = CharTable(root / "8105.dict.yaml")
    codes = defaultdict(list)
    for name in dict_names:
        path = root / f"{name}.dict.yaml"
        for _, parts in dict_fields(path):
            word = parts[0]
            if len(parts) >= 3 and not parts[1].isdigit():
                code = parts[1]
            else:
                code = " ".join(table.best[c] for c in word if c in table.best)
                if len(code.split()) != len(word.replace("·", "")):
                    continue
            text = parts[-1] if want_weights else "0"
            weight = int(text) if text.isdigit() else 0
            codes[code].append((word, weight, name))
    return codes