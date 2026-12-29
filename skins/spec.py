#!/usr/bin/env python3
"""MyRime 手机端键盘皮肤共享规格（供 iOS 元书 build.py 与 Android Trime build_trime.py 共用）。"""

import json

SKIN_NAME = "MyRime"

# ---------------------------------------------------------------- 配色
ACCENT = "#007AFF"               # 系统蓝：发送键、返回键

COLORS = {
    "light": {
        "keyboard_bg": "#FFFFFF03",  # 元书几乎全透明；Trime 用 preview_glass 作纯色底
        "key": "#FFFFFF",
        "key_hl": "#D1D4DA",
        "func": "#FFFFFF",
        "func_hl": "#D1D4DA",
        "shadow": "#00000026",
        "text": "#000000",
        "text_dim": "#8E8E93",
        "accent": ACCENT,
        "accent_hl": "#0062CC",
        "accent_text": "#FFFFFF",
        "toolbar_btn": "#FFFFFF03",
        "toolbar_btn_hl": "#0000001A",
        "hint_bg": "#FFFFFF",
        "hint_border": "#C6C6C8",
        "hint_selected": "#D1D4DA",
        "separator": "#C6C6C8",
        "candidate_hl": "#0000001A",
        "preview_glass": "#E3E5EA",  # 模拟浅色系统容器底色
    },
    "dark": {
        "keyboard_bg": "#FFFFFF03",
        "key": "#FFFFFF33",
        "key_hl": "#FFFFFF1A",
        "func": "#FFFFFF33",
        "func_hl": "#FFFFFF1A",
        "shadow": None,
        "text": "#FFFFFF",
        "text_dim": "#98989D",
        "accent": ACCENT,
        "accent_hl": "#0062CC",
        "accent_text": "#FFFFFF",
        "toolbar_btn": "#FFFFFF03",
        "toolbar_btn_hl": "#FFFFFF1A",
        "hint_bg": "#6C6C70",
        "hint_border": "#6C6C70",
        "hint_selected": "#FFFFFF33",
        "separator": "#48484A",
        "candidate_hl": "#FFFFFF1A",
        "preview_glass": "#2C2C2E",  # 模拟深色系统容器底色
    },
}

# ---------------------------------------------------------------- 键盘规格
ROW1 = "qwertyuiop"
ROW2 = "asdfghjkl"
ROW3 = "zxcvbnm"

EDGE_CELL = 0.15
EDGE_VISUAL = 0.13

# 逗号长按横滑菜单：(id_suffix, label, action_kind, value, yuanshu_font_size)
# action_kind:
#   "enter"  -> 回车
#   "char"   -> 走 Rime 引擎的 ASCII 按键（如 ` 触发双拼反查、] 触发虎码重复上屏）
#   "symbol" -> 直接上屏字符
PUNCT_LONG_ITEMS = [
    ("newline", "换行", "enter", "Return", 14),
    ("period", "。", "char", ".", 22),
    ("question", "？", "char", "?", 22),
    ("exclam", "！", "char", "!", 22),
    ("at", "@", "symbol", "@", 22),
    ("rbracket", "]", "char", "]", 22),
    ("backtick", "`", "char", "`", 22),
]

NUMERIC_LEFT = ["@", "%", "-"]
NUMERIC_TOOLBAR = ["。", "？", "！", "…", "（", "）", ".", "-"]
NUMERIC_TOOLBAR_EN = [",", "?", "!", ":", "(", ")", ".", "-"]

SYMBOL_BAR = ["（", "）", ".", "@", "。", "？", "！", "-"]   # 符号页顶部的快捷符号
SYMBOL_BAR_EN = ["(", ")", ".", "@", ",", "?", "!", "-"]   # 英文符号页顶部的快捷符号
SYMBOL_MAIN_ROW1 = "1234567890"
SYMBOL_MAIN_ROW2 = ["-", "/", "：", "～", "（", "）", "…", "@", "“", "”"]
SYMBOL_MAIN_ROW3 = ["。", "，", "、", "？", "！", "."]
SYMBOL_MAIN_EN_ROW2 = ["-", "/", ":", ";", "(", ")", "$", "&", "@", "\""]
SYMBOL_MAIN_EN_ROW3 = [".", ",", "?", "!", "'", "_"]

# (键盘类型名, 分类栏上的标签, 是否图标, 符号)。符号按 10 + 10 + 剩下的排三行，第三行两端是 123 和删除。
SYMBOL_PAGES = [
    ("symbolCommon", "clock", True,
     ["_", "—", "；", "|", "%", "+", "-", "×", "÷", "=",
      "【", "】", "{", "}", "《", "》", "#", "$", "&", "·",
      "「", "」", "<", ">", "^", "*"]),
    ("symbolZh", "中", False,
     ["，", "。", "、", "；", "：", "？", "！", "…", "—", "·",
      "“", "”", "‘", "’", "（", "）", "《", "》", "〈", "〉",
      "「", "」", "『", "』", "【", "】", "～"]),
    ("symbolEn", "英", False,
     [",", ".", ";", ":", "?", "!", "'", "\"", "`", "~",
      "(", ")", "[", "]", "{", "}", "<", ">", "/", "\\",
      "|", "_", "+", "=", "*", "&", "^"]),
    ("symbolBracket", "【】", False,
     ["（", "）", "【", "】", "《", "》", "〈", "〉", "「", "」",
      "『", "』", "〔", "〕", "［", "］", "｛", "｝", "〖", "〗",
      "(", ")", "[", "]", "{", "}", "«"]),
    ("symbolCurrency", "$¥", False,
     ["￥", "¥", "$", "€", "£", "¢", "₩", "₽", "₹", "฿",
      "₫", "₱", "₺", "₴", "₦", "₪", "₡", "₲", "₵", "₸",
      "元", "角", "分", "%", "‰", "‱"]),
    ("symbolMath", "+÷", False,
     ["+", "−", "×", "÷", "=", "≠", "≈", "±", "<", ">",
      "≤", "≥", "√", "∞", "°", "∑", "∫", "π", "∈", "∉",
      "∩", "∪", "⊂", "⊃", "∠", "⊥", "∴"]),
    ("symbolNumber", "①", False,
     ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩",
      "Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ", "Ⅴ", "Ⅵ", "Ⅶ", "Ⅷ", "Ⅸ", "Ⅹ",
      "⑴", "⑵", "⑶", "⑷", "⑸", "⑹", "⑺"]),
]


def to_yaml(obj, indent=0):
    """足够用的 YAML 输出：字符串一律加双引号（JSON 字符串也是合法 YAML）。"""
    pad = "  " * indent
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        lines = []
        for k, v in obj.items():
            key = json.dumps(k, ensure_ascii=False) if not k.isidentifier() else k
            inline_list = isinstance(v, list) and all(not isinstance(x, (dict, list)) for x in v)
            if isinstance(v, (dict, list)) and v and not inline_list:
                lines.append("%s%s:\n%s" % (pad, key, to_yaml(v, indent + 1)))
            else:
                lines.append("%s%s: %s" % (pad, key, to_yaml(v, 0)))
        return "\n".join(lines)
    if isinstance(obj, list):
        if not obj:
            return "[]"
        if all(not isinstance(x, (dict, list)) for x in obj):
            return "[" + ", ".join(to_yaml(x) for x in obj) + "]"
        lines = []
        for v in obj:
            body = to_yaml(v, indent + 1).lstrip()
            lines.append("%s- %s" % (pad, body))
        return "\n".join(lines)
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if isinstance(obj, float):
        return ("%g" % obj)
    if isinstance(obj, int):
        return str(obj)
    return json.dumps(obj, ensure_ascii=False)
