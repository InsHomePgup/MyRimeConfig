#!/usr/bin/env python3
"""从 Rime 用户词库导出文件生成「回灌候选」清单（不自动改词库）。

前置：先生成用户词库导出文件 `*.userdb.txt`。
  - 小狼毫：托盘右键 →「用户词典」→「同步用户数据」（需要 installation.yaml 里配置 sync_dir）；
  - 或在其它设备执行 Rime 的「同步」后，把 sync/<设备名>/*.userdb.txt 拷过来。
用法:
    python3 scripts/user_vocab_candidates.py
    python3 scripts/user_vocab_candidates.py --userdb-txt /path/to/rime_ice.userdb.txt

输出：data/user_vocab_candidates.tsv（已被 .gitignore 忽略），列：
  词、用户权重、当前词库权重、建议（新增 / 提权 / 已足够）
人工确认后再把「新增/提权」的词写进 cn_dicts/modern|brands|dev.dict.yaml。
"""

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictlib import CN_DIR, REPO, has_pinyin, iter_dict_body  # noqa: E402

OUT = REPO / "data" / "user_vocab_candidates.tsv"
CJK = re.compile(r"^[\u4e00-\u9fff]{2,8}$")
MIN_USER_WEIGHT = 3
PROMOTE_BELOW = 300


def find_exports():
    found = list(Path("/mnt/c/Users").glob("*/AppData/Roaming/Rime/sync/*/*.userdb.txt"))
    here = Path.home()
    for base in (here / ".config" / "ibus" / "rime", here / ".local" / "share" / "fcitx5" / "rime"):
        found += list(base.glob("sync/*/*.userdb.txt"))
    return found


def load_user_words(path):
    """Rime 导出格式不稳定，按「首列=词，最后一个数字=权重」宽松解析。"""
    words = defaultdict(int)
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        word = parts[0].strip()
        weight = 0
        for col in reversed(parts[1:]):
            if col.strip().isdigit():
                weight = int(col.strip())
                break
        words[word] = max(words[word], weight)
    return words


def load_dict_weights():
    weights = {}
    for name in ("base", "ext", "tencent"):
        for _, parts in iter_dict_entries(CN_DIR / f"{name}.dict.yaml"):
            w = parts[0]
            wt = int(parts[-1]) if parts[-1].isdigit() else 0
            weights[w] = max(weights.get(w, 0), wt)
    return weights


def iter_dict_entries(path):
    for lineno, line in iter_dict_body(path):
        yield lineno, line.split("\t")


def main():
    ap = argparse.ArgumentParser(description="生成用户词库回灌候选")
    ap.add_argument("--userdb-txt", help="指定 *.userdb.txt 导出文件")
    ap.add_argument("--min-weight", type=int, default=MIN_USER_WEIGHT, help="用户权重下限")
    args = ap.parse_args()

    candidates = [Path(args.userdb_txt)] if args.userdb_txt else find_exports()
    candidates = [p for p in candidates if p.is_file()]
    if not candidates:
        sys.exit(
            "!!! 未找到 *.userdb.txt 导出文件。\n"
            "    小狼毫：托盘右键 →「用户词典」→「同步用户数据」（需 sync_dir 可写），\n"
            "    或用 --userdb-txt 指定其它设备同步出来的导出文件。"
        )

    user = defaultdict(int)
    for path in candidates:
        for word, weight in load_user_words(path).items():
            user[word] = max(user[word], weight)
        print(f"读取 {path}：累计 {len(user)} 个词")

    dict_weights = load_dict_weights()
    rows = []
    for word, weight in sorted(user.items(), key=lambda kv: -kv[1]):
        if weight < args.min_weight or not CJK.match(word):
            continue
        base = dict_weights.get(word, 0)
        if base >= 3000:
            continue
        suggestion = "新增" if base == 0 else ("提权" if base < PROMOTE_BELOW else "已足够")
        rows.append((word, weight, base, suggestion))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        "词\t用户权重\t词库权重\t建议\n"
        + "".join(f"{w}\t{uw}\t{bw}\t{s}\n" for w, uw, bw, s in rows),
        encoding="utf-8",
    )
    by = defaultdict(int)
    for _, _, _, s in rows:
        by[s] += 1
    print(f"输出 {len(rows)} 条 -> {OUT.relative_to(REPO)}（{dict(by)}）")
    print("提示：只生成清单，确认后再写进 cn_dicts/modern|brands|dev.dict.yaml（权重 >=3000）。")


if __name__ == "__main__":
    main()