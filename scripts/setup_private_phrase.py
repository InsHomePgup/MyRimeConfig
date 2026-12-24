#!/usr/bin/env python3
"""生成 info.json（个人短语，已 gitignore，不会提交）。

用法:
    python3 scripts/setup_private_phrase.py

按提示填写姓名、身份证号、手机号，留空跳过；再次运行会保留已有的其他编码。
deploy-yuanshu.py 部署时会自动把它转换成 rime/private_phrase.txt 再传到手机。
"""

import json
import os
import re
import sys

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(REPO_DIR, "info.json")
FIELDS = (
    ("姓名", "xm"),
    ("身份证号", "sf"),
    ("手机号", "sj"),
)


def read_existing(path):
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k).lower(): str(v) for k, v in data.items()}


def ask(label, default_code, existing):
    code = input("%s 编码 [%s]: " % (label, default_code)).strip() or default_code
    if not re.fullmatch(r"[A-Za-z]+", code):
        sys.exit("!!! 编码只能是英文字母: %s" % code)
    code = code.lower()
    hint = "（留空保留原值）" if code in existing else "（留空跳过）"
    value = input("%s%s: " % (label, hint)).strip()
    if value:
        if any(ch in value for ch in "\t\r\n"):
            sys.exit("!!! 内容不能包含制表符或换行")
        return code, value
    if code in existing:
        return code, existing[code]
    return code, None


def main():
    existing = read_existing(TARGET)
    entries = dict(existing)
    for label, default_code in FIELDS:
        code, value = ask(label, default_code, existing)
        if value is not None:
            entries[code] = value

    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    with open(TARGET, "w", encoding="utf-8") as fh:
        json.dump(entries, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.chmod(TARGET, 0o600)
    print(">>> 已写入 %s（%d 条）" % (TARGET, len(entries)))


if __name__ == "__main__":
    main()
