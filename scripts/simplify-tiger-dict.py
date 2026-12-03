#!/usr/bin/env python3
"""将虎码单字词典 (rime/tiger.dict.yaml) 优化为「最简首选出字」（出简不出全）。

规则：
1. 按编码长度从短到长（1 -> 2 -> 3 -> 4 ...）依次判定：
   - 某个字在当前长度 L 的某个编码上排首位（同码权重最高，权重相同时取原文件最靠前的条目），
     则保留该字在长度 L 的所有首位编码（自然保留同长度容错码，如 燕 ldac/ladc、攀 ebb/bbe），
     并删除该字的其他所有编码（包括更短的非首位编码如 己 vj、以及更长的全码/降重码如 禁 eefs、隶 bks）。
   - 在长度 L 被锁定的字立即从后续长度中移除其他词条，使让出的编码可以让次选字在更长编码上递补成为首位。
2. 对在任何长度下都从未排到首位的字，保留其最短编码长度的全部条目（并对同字同码去重）。
3. 保证零丢字、幂等性（重复运行无变化），并原样保留文件头、注释、空行及原有的 LF/CRLF 换行符。

用法：
    python3 scripts/simplify-tiger-dict.py
    python3 scripts/simplify-tiger-dict.py --dry-run --check 禁 以 己 隶
    python3 scripts/simplify-tiger-dict.py input.dict.yaml -o output.dict.yaml
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import os
import sys
import tempfile

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DICT = os.path.join(REPO_DIR, "rime", "tiger.dict.yaml")


@dataclass(frozen=True)
class Entry:
    line_idx: int
    text: str
    code: str
    weight: int | float


def _parse_weight(raw: str) -> int | float:
    text = raw.strip()
    if not text:
        return 0
    try:
        return int(text)
    except ValueError:
        return float(text)


def parse_dict(lines: list[str]) -> tuple[int, list[Entry]]:
    """解析 Rime dict.yaml，返回 YAML 头结束行号与词条列表。"""
    header_end = None
    for idx, line in enumerate(lines):
        if line.strip() == "...":
            header_end = idx
            break
    if header_end is None:
        raise ValueError("未找到 YAML 头结束标记 '...'")

    entries: list[Entry] = []
    for idx in range(header_end + 1, len(lines)):
        stripped = lines[idx].strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = lines[idx].rstrip("\r\n").split("\t")
        if len(parts) < 2:
            raise ValueError(f"第 {idx + 1} 行格式异常（不足两列）: {lines[idx]!r}")
        text = parts[0]
        code = parts[1]
        weight = _parse_weight(parts[2]) if len(parts) >= 3 else 0
        entries.append(Entry(line_idx=idx, text=text, code=code, weight=weight))

    return header_end, entries


def rank_one_line_ids(entries: list[Entry]) -> set[int]:
    """返回每个编码下排在第一位（权重最高，同权重取靠前者）的词条 line_idx。"""
    best_by_code: dict[str, Entry] = {}
    for entry in entries:
        cur = best_by_code.get(entry.code)
        if cur is None or (entry.weight, -entry.line_idx) > (cur.weight, -cur.line_idx):
            best_by_code[entry.code] = entry
    return {entry.line_idx for entry in best_by_code.values()}


def _dedup_keep_best(items: list[Entry]) -> list[Entry]:
    """同一字在同一编码下若有重复条目，保留权重最高/最靠前的一条。"""
    best: dict[str, Entry] = {}
    for entry in items:
        cur = best.get(entry.code)
        if cur is None or (entry.weight, -entry.line_idx) > (cur.weight, -cur.line_idx):
            best[entry.code] = entry
    return list(best.values())


def simplify_entries(entries: list[Entry]) -> set[int]:
    """计算最简首选出字后需要保留的词条 line_idx 集合。"""
    if not entries:
        return set()

    remaining = list(entries)
    decided: dict[str, list[Entry]] = {}
    max_len = max(len(e.code) for e in remaining)

    for length in range(1, max_len + 1):
        r1_ids = rank_one_line_ids(remaining)
        by_char: dict[str, list[Entry]] = defaultdict(list)
        for entry in remaining:
            by_char[entry.text].append(entry)

        newly_decided: dict[str, list[Entry]] = {}
        for text, items in by_char.items():
            if text in decided:
                continue
            r1_at_len = [
                e for e in items if len(e.code) == length and e.line_idx in r1_ids
            ]
            if r1_at_len:
                newly_decided[text] = _dedup_keep_best(r1_at_len)

        if newly_decided:
            decided.update(newly_decided)
            kept_decided_ids = {e.line_idx for items in decided.values() for e in items}
            remaining = [
                e for e in remaining
                if (e.text not in decided) or (e.line_idx in kept_decided_ids)
            ]

    keep_ids = {e.line_idx for items in decided.values() for e in items}

    undecided_by_char: dict[str, list[Entry]] = defaultdict(list)
    for entry in remaining:
        if entry.text not in decided:
            undecided_by_char[entry.text].append(entry)

    for items in undecided_by_char.values():
        min_len = min(len(e.code) for e in items)
        shortest = _dedup_keep_best([e for e in items if len(e.code) == min_len])
        for entry in shortest:
            keep_ids.add(entry.line_idx)

    orig_chars = {e.text for e in entries}
    kept_chars = {e.text for e in entries if e.line_idx in keep_ids}
    if orig_chars != kept_chars:
        missing = orig_chars - kept_chars
        raise AssertionError(f"精简后出现丢字: {sorted(missing)[:10]}")

    return keep_ids


def write_atomic(path: str, content: str) -> None:
    """使用同目录临时文件原子写入，保持原始换行符不做转换。"""
    parent = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp_path = tempfile.mkstemp(prefix=".simplify-tiger-", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def format_codes(items: list[Entry]) -> str:
    return ", ".join(e.code for e in items)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="将虎码单字词典优化为最简首选出字（出简不出全）"
    )
    parser.add_argument(
        "dict_path",
        nargs="?",
        default=DEFAULT_DICT,
        help=f"输入词典路径（默认: {DEFAULT_DICT}）",
    )
    parser.add_argument(
        "-o", "--output",
        help="输出词典路径（默认原地更新输入文件）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只预览统计和抽样结果，不写入文件",
    )
    parser.add_argument(
        "--check",
        nargs="+",
        metavar="CHAR",
        help="打印指定单字精简前后的编码对比",
    )
    args = parser.parse_args()

    with open(args.dict_path, "r", encoding="utf-8", newline="") as f:
        lines = f.read().splitlines(keepends=True)

    header_end, entries = parse_dict(lines)
    keep_ids = simplify_entries(entries)

    kept_entries = [e for e in entries if e.line_idx in keep_ids]
    removed_count = len(entries) - len(kept_entries)
    unique_chars = len({e.text for e in kept_entries})
    len_counts = Counter(len(e.code) for e in kept_entries)
    len_summary = " / ".join(f"{k}码: {len_counts[k]}" for k in sorted(len_counts))

    print(f"词典: {args.dict_path}")
    print(f"原词条: {len(entries)} -> 精简后: {len(kept_entries)}（移除 {removed_count} 条，保留 {unique_chars} 字）")
    print(f"码长分布: {len_summary}")

    if args.check:
        orig_by_char: dict[str, list[Entry]] = defaultdict(list)
        kept_by_char: dict[str, list[Entry]] = defaultdict(list)
        for e in entries:
            orig_by_char[e.text].append(e)
        for e in kept_entries:
            kept_by_char[e.text].append(e)
        print("抽样检查:")
        for ch in args.check:
            before = format_codes(orig_by_char.get(ch, [])) or "(无)"
            after = format_codes(kept_by_char.get(ch, [])) or "(无)"
            print(f"  {ch}: {before} -> {after}")

    output_path = args.output or args.dict_path
    if args.dry_run:
        print("(--dry-run 模式，未写入文件)")
        return 0

    same_target = os.path.abspath(output_path) == os.path.abspath(args.dict_path)
    if same_target and removed_count == 0:
        print("词典已是最简状态，无需写入。")
        return 0

    kept_lines = [
        line for idx, line in enumerate(lines)
        if idx <= header_end or not line.strip() or line.strip().startswith("#") or idx in keep_ids
    ]
    write_atomic(output_path, "".join(kept_lines))
    print(f"已写入: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
