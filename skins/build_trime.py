#!/usr/bin/env python3
"""从共享规格 skins/spec.py 生成 Android Trime 主题文件 rime/myrime.trime.yaml。

用法:
    python3 skins/build_trime.py
"""

import math
import os
import re

from spec import (
    ACCENT,
    COLORS,
    NUMERIC_LEFT,
    PUNCT_LONG_ITEMS,
    ROW1,
    ROW2,
    ROW3,
    SKIN_NAME,
    SYMBOL_MAIN_ROW1,
    SYMBOL_MAIN_ROW2,
    SYMBOL_MAIN_ROW3,
    SYMBOL_PAGES,
    to_yaml,
)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
OUT_PATH = os.path.join(REPO_ROOT, "rime", "myrime.trime.yaml")

COMMON_COLORS = {
    "accent_back_color",
    "hilited_accent_back_color",
    "accent_text_color",
    "tab_selected_back_color",
    "transparent_color",
}


def trime_color(hex_str):
    """把 #RRGGBB 或 #RRGGBBAA 转为 Trime 的 0xAARRGGBB 格式。"""
    s = hex_str.lstrip("#").upper()
    if len(s) == 6:
        return "0xFF" + s
    if len(s) == 8:
        rrggbb, aa = s[:6], s[6:]
        return "0x" + aa + rrggbb
    raise ValueError("不支持的颜色格式: %s" % hex_str)


def blend_over(fg_hex, bg_hex):
    """将半透明前景色叠加到不透明背景色上，返回不透明 #RRGGBB。"""
    fg = fg_hex.lstrip("#")
    bg = bg_hex.lstrip("#")
    fr, fg_c, fb = int(fg[0:2], 16), int(fg[2:4], 16), int(fg[4:6], 16)
    fa = (int(fg[6:8], 16) / 255.0) if len(fg) == 8 else 1.0
    br, bg_c, bb = int(bg[0:2], 16), int(bg[2:4], 16), int(bg[4:6], 16)
    r = round(fr * fa + br * (1.0 - fa))
    g = round(fg_c * fa + bg_c * (1.0 - fa))
    b = round(fb * fa + bb * (1.0 - fa))
    return "#%02X%02X%02X" % (r, g, b)


def build_color_schemes():
    """基于 spec.COLORS 构造浅色（default）和深色（dark）两套配色。"""
    schemes = {}
    for mode, scheme_id, display_name in (
        ("light", "default", "%s 浅色" % SKIN_NAME),
        ("dark", "dark", "%s 深色" % SKIN_NAME),
    ):
        c = COLORS[mode]
        bg_hex = c["preview_glass"]
        key_hex = c["key"] if len(c["key"].lstrip("#")) == 6 else blend_over(c["key"], bg_hex)
        key_hl_hex = "#3F3F41" if mode == "dark" else c["key_hl"]
        popup_bg_hex = c["hint_bg"]
        popup_hl_hex = "#88888C" if mode == "dark" else c["hint_selected"]

        bg = trime_color(bg_hex)
        key_bg = trime_color(key_hex)
        key_hl = trime_color(key_hl_hex)
        text = trime_color(c["text"])
        dim = trime_color(c["text_dim"])
        cand_hl = trime_color(c["candidate_hl"])
        sep = trime_color(c["separator"])
        accent = trime_color(c["accent"])
        accent_hl = trime_color(c["accent_hl"])
        accent_text = trime_color(c["accent_text"])
        popup_bg = trime_color(popup_bg_hex)
        popup_hl = trime_color(popup_hl_hex)

        schemes[scheme_id] = {
            "name": display_name,
            "author": "MyRimeConfig",
            "light_scheme": "default",
            "dark_scheme": "dark",
            "back_color": bg,
            "root_background": bg,
            "candidate_background": bg,
            "keyboard_back_color": bg,
            "text_back_color": bg,
            "border_color": sep,
            "candidate_separator_color": sep,
            "text_color": text,
            "hilited_text_color": text,
            "hilited_back_color": bg,
            "candidate_text_color": text,
            "comment_text_color": dim,
            "hilited_candidate_text_color": text,
            "hilited_candidate_back_color": cand_hl,
            "hilited_comment_text_color": dim,
            "label_color": dim,
            "hilited_label_color": text,
            "hilited_candidate_button_color": cand_hl,
            "key_back_color": key_bg,
            "key_text_color": text,
            "key_symbol_color": dim,
            "key_border_color": trime_color("#00000000"),
            "hilited_key_back_color": key_hl,
            "hilited_key_text_color": text,
            "hilited_key_symbol_color": dim,
            "off_key_back_color": key_bg,
            "off_key_text_color": text,
            "off_key_symbol_color": dim,
            "hilited_off_key_back_color": key_hl,
            "hilited_off_key_text_color": text,
            "hilited_off_key_symbol_color": dim,
            "on_key_back_color": key_bg,
            "on_key_text_color": text,
            "on_key_symbol_color": dim,
            "hilited_on_key_back_color": key_hl,
            "hilited_on_key_text_color": text,
            "hilited_on_key_symbol_color": dim,
            "popup_back_color": popup_bg,
            "popup_text_color": text,
            "hilited_popup_back_color": popup_hl,
            "hilited_popup_text_color": text,
            "preview_back_color": popup_bg,
            "preview_text_color": text,
            "long_text_color": text,
            "long_text_back_color": key_bg,
            "accent_back_color": accent,
            "hilited_accent_back_color": accent_hl,
            "accent_text_color": accent_text,
            "tab_selected_back_color": cand_hl,
            "transparent_color": trime_color("#00000000"),
        }
    return schemes


def sym_key_id(ch):
    return "sym_" + "_".join("%04x" % ord(c) for c in ch)


def accent_key_props(click_name, width=None, **extra):
    node = {
        "click": click_name,
        "key_back_color": "accent_back_color",
        "hilited_key_back_color": "hilited_accent_back_color",
        "key_text_color": "accent_text_color",
        "hilited_key_text_color": "accent_text_color",
    }
    if width is not None:
        node["width"] = width
    node.update(extra)
    return node


def build_preset_keys():
    keys = {
        "Shift_L": {"label": "⇧", "send": "Shift_L", "shift_lock": "long", "functional": True},
        "BackSpace": {"label": "⌫", "send": "BackSpace", "repeatable": True, "functional": True},
        "Return": {"label": "enter_labels", "send": "Return", "functional": True},
        "Return_plain": {"label": "↵", "send": "Return", "functional": True},
        "space": {"repeatable": False, "functional": False, "send": "space"},
        "space_label": {"label": "空格", "repeatable": False, "functional": False, "send": "space"},
        "Mode_switch": {"toggle": "ascii_mode", "send": "Mode_switch", "states": ["中", "英"], "functional": False},
        "Hide": {"label": "收起", "send": "BACK"},
        "Menu": {"label": "方案", "send": "Menu"},
        "Settings": {"label": "设置", "send": "SETTINGS"},
        "clipboard_window": {"label": "剪贴板", "send": "function", "command": "clipboard_window", "option": "0"},
        "collection_window": {"label": "常用", "send": "function", "command": "clipboard_window", "option": "1"},
        "comma_key": {"label": "，", "send": "comma"},
        "Keyboard_default": {"label": "←", "send": "Eisu_toggle", "select": ".default", "functional": False},
        "Keyboard_symbolMain": {"label": "123", "send": "Eisu_toggle", "select": "symbolMain", "functional": True},
        "Keyboard_numeric": {"label": "123", "send": "Eisu_toggle", "select": "numeric", "functional": False},
        "Keyboard_moreSymbols": {"label": "符号", "send": "Eisu_toggle", "select": "symbolCommon", "functional": True},
        "Keyboard_symbolMain_from_numeric": {
            "label": "符号", "send": "Eisu_toggle", "select": "symbolMain", "functional": False,
        },
    }

    # 逗号长按面板（源自 spec.PUNCT_LONG_ITEMS）
    char_send_map = {
        ".": "period",
        "?": "question",
        "!": "exclam",
        "`": "grave",
        "]": "bracketright",
    }
    for suf, label, kind, val, _ in PUNCT_LONG_ITEMS:
        pid = "punct_" + suf
        if kind == "enter":
            keys[pid] = {"label": label, "send": val}
        elif kind == "char":
            keys[pid] = {"label": label, "send": char_send_map[val]}
        else:
            keys[pid] = {"label": label, "commit": val}

    # 更多符号分类切换键
    for kb, label, is_icon, _ in SYMBOL_PAGES:
        tab_label = "常用" if is_icon else label
        keys["Keyboard_" + kb] = {
            "label": tab_label, "send": "Eisu_toggle", "select": kb, "functional": False,
        }

    # 所有直接上屏的符号键
    all_symbols = (
        list(SYMBOL_MAIN_ROW1)
        + list(SYMBOL_MAIN_ROW2)
        + list(SYMBOL_MAIN_ROW3)
        + list(NUMERIC_LEFT)
        + list("1234567890.")
    )
    for _, _, _, chars in SYMBOL_PAGES:
        all_symbols.extend(chars)
    for ch in all_symbols:
        kid = sym_key_id(ch)
        if kid not in keys:
            keys[kid] = {"label": ch, "commit": ch}

    return keys


def build_preset_keyboards():
    # PopupKeyboardUi 从中心(focusColumn=1)先右后左排布：
    # [。, ？, 换行, ！, @, ], `] -> 屏幕从左到右显示：换行 | 。(默认) | ？ | ！ | @ | ] | `
    punct_by_suf = {suf: "punct_" + suf for suf, _, _, _, _ in PUNCT_LONG_ITEMS}
    punct_popup = [
        punct_by_suf["period"],
        punct_by_suf["question"],
        punct_by_suf["newline"],
        punct_by_suf["exclam"],
        punct_by_suf["at"],
        punct_by_suf["rbracket"],
        punct_by_suf["backtick"],
    ]

    # 1. 主拼音/英文键盘
    default_keys = []
    for ch in ROW1:
        default_keys.append({"click": ch})
    default_keys.append({"width": 5})
    for ch in ROW2:
        default_keys.append({"click": ch})
    default_keys.append({"width": 5})
    default_keys.extend([
        {"click": "Shift_L", "width": 13},
        {"width": 2},
    ])
    for ch in ROW3:
        default_keys.append({"click": ch})
    default_keys.extend([
        {"width": 2},
        {"click": "BackSpace", "width": 13},
        {"click": "Keyboard_symbolMain", "width": 15},
        {
            "click": "comma_key",
            "width": 10,
            "label_symbol": "。",
            "swipe_up": punct_by_suf["period"],
            "popup": punct_popup,
        },
        {"click": "space", "width": 42},
        {"click": "Mode_switch", "width": 11},
        {"click": "Return", "width": 22},
    ])

    # 2. 主符号页
    symbol_main_keys = []
    for ch in SYMBOL_MAIN_ROW1:
        symbol_main_keys.append({"click": sym_key_id(ch)})
    for ch in SYMBOL_MAIN_ROW2:
        symbol_main_keys.append({"click": sym_key_id(ch)})
    symbol_main_keys.extend([
        {"click": "Keyboard_moreSymbols", "width": 13},
        {"width": 2},
    ])
    row3_w = math.floor(70.0 / len(SYMBOL_MAIN_ROW3) * 100) / 100.0
    for ch in SYMBOL_MAIN_ROW3:
        symbol_main_keys.append({"click": sym_key_id(ch), "width": row3_w})
    symbol_main_keys.extend([
        {"width": 2},
        {"click": "BackSpace", "width": 13},
        accent_key_props("Keyboard_default", width=15),
        {"click": "Keyboard_numeric", "label": "12/34", "width": 10},
        {"click": "space_label", "width": 53},
        {"click": "Return", "width": 22},
    ])

    # 3. 九宫格数字键盘
    numeric_keys = [
        {"click": sym_key_id(NUMERIC_LEFT[0]), "width": 17},
        {"click": sym_key_id("1"), "width": 22},
        {"click": sym_key_id("2"), "width": 22},
        {"click": sym_key_id("3"), "width": 22},
        {"click": "BackSpace", "width": 17},

        {"click": sym_key_id(NUMERIC_LEFT[1]), "width": 17},
        {"click": sym_key_id("4"), "width": 22},
        {"click": sym_key_id("5"), "width": 22},
        {"click": sym_key_id("6"), "width": 22},
        {"click": "space_label", "width": 17},

        {"click": sym_key_id(NUMERIC_LEFT[2]), "width": 17},
        {"click": sym_key_id("7"), "width": 22},
        {"click": sym_key_id("8"), "width": 22},
        {"click": sym_key_id("9"), "width": 22},
        {"click": "Return_plain", "width": 17},

        accent_key_props("Keyboard_default", width=17),
        {"click": "Keyboard_symbolMain_from_numeric", "width": 22},
        {"click": sym_key_id("0"), "width": 22},
        {"click": sym_key_id("."), "width": 22},
        {"click": "Return", "width": 17},
    ]

    keyboards = {
        "default": {
            "name": "%s 拼音" % SKIN_NAME,
            "author": "MyRimeConfig",
            "ascii_mode": 0,
            "reset_ascii_mode": False,
            "width": 10,
            "height": 54,
            "columns": 30,
            "lock": True,
            "keys": default_keys,
        },
        "symbolMain": {
            "name": "%s 符号" % SKIN_NAME,
            "author": "MyRimeConfig",
            "ascii_mode": 0,
            "reset_ascii_mode": False,
            "width": 10,
            "height": 54,
            "columns": 30,
            "lock": True,
            "keys": symbol_main_keys,
        },
        "numeric": {
            "name": "%s 数字" % SKIN_NAME,
            "author": "MyRimeConfig",
            "ascii_mode": 0,
            "reset_ascii_mode": False,
            "width": 22,
            "height": 54,
            "columns": 30,
            "lock": True,
            "keys": numeric_keys,
        },
    }

    # 4. 更多符号（7 个分类页）
    tab_w = math.floor(85.0 / len(SYMBOL_PAGES) * 100) / 100.0
    for active_kb, active_label, active_icon, chars in SYMBOL_PAGES:
        page_keys = []
        for ch in chars[:20]:
            page_keys.append({"click": sym_key_id(ch)})
        row3 = chars[20:27]
        w3 = math.floor(70.0 / max(len(row3), 1) * 100) / 100.0
        page_keys.extend([
            {"click": "Keyboard_symbolMain", "width": 13},
            {"width": 2},
        ])
        for ch in row3:
            page_keys.append({"click": sym_key_id(ch), "width": w3})
        page_keys.extend([
            {"width": 2},
            {"click": "BackSpace", "width": 13},
            accent_key_props("Keyboard_default", width=15),
        ])
        for kb, label, _, _ in SYMBOL_PAGES:
            is_active = kb == active_kb
            tab_node = {
                "click": "Keyboard_" + kb,
                "width": tab_w,
                "key_back_color": "tab_selected_back_color" if is_active else "transparent_color",
                "hilited_key_back_color": "tab_selected_back_color",
                "key_text_color": "key_text_color" if is_active else "key_symbol_color",
                "hilited_key_text_color": "key_text_color",
            }
            if len(label) > 1:
                tab_node["key_text_size"] = 13
            else:
                tab_node["key_text_size"] = 16
            page_keys.append(tab_node)

        keyboards[active_kb] = {
            "name": "%s %s" % (SKIN_NAME, "常用" if active_icon else active_label),
            "author": "MyRimeConfig",
            "ascii_mode": 0,
            "reset_ascii_mode": False,
            "width": 10,
            "height": 54,
            "columns": 30,
            "lock": True,
            "keys": page_keys,
        }

    return keyboards


def build_trime_doc():
    return {
        "config_version": "3.0",
        "name": SKIN_NAME,
        "author": "MyRimeConfig",
        "style": {
            "auto_caps": False,
            "candidate_padding": 8,
            "candidate_spacing": 0.0,
            "candidate_text_size": 20,
            "candidate_view_height": 44,
            "candidate_corner_radius": 6,
            "comment_height": 12,
            "comment_position": "right",
            "comment_text_size": 12,
            "horizontal_gap": 6,
            "vertical_gap": 10,
            "keyboard_padding": 2,
            "keyboard_padding_left": 2,
            "keyboard_padding_right": 2,
            "keyboard_padding_bottom": 2,
            "keyboard_padding_land": 24,
            "keyboard_padding_land_bottom": 2,
            "key_height": 54,
            "key_long_text_size": 15,
            "key_text_size": 22,
            "key_width": 10.0,
            "label_text_size": 20,
            "keyboard_height": 224,
            "keyboard_height_land": 184,
            "popup_width": 44,
            "popup_height": 44,
            "popup_key_height": 44,
            "popup_bottom_margin": 62,  # Trime 从按键底边起算，需大于行高（~56dp）让长按菜单浮在按键上方
            "popup_text_size": 20,
            "reset_ascii_mode_on_focus_change": False,
            "round_corner": 8,
            "shadow_radius": 0.0,
            "symbol_text_size": 11,
            "enter_label_mode": 0,
            "enter_labels": {
                "go": "前往",
                "done": "完成",
                "next": "下一项",
                "pre": "上一项",
                "search": "搜索",
                "send": "发送",
                "default": "↵",
            },
        },
        "preedit": {
            "horizontal_padding": 10,
            "top_end_radius": 4,
            "alpha": 0.92,
            "foreground": {
                "font_size": 16,
            },
        },
        "window": {
            "insets": {"vertical": 4, "horizontal": 4},
            "item_padding": {"vertical": 4, "horizontal": 6},
            "corner_radius": 8,
            "foreground": {
                "label_font_size": 16,
                "text_font_size": 20,
                "comment_font_size": 12,
            },
        },
        "tool_bar": {
            "button_spacing": 6,
            "back_style": "ic@arrow-left",
            "primary_button": {
                "background": {
                    "type": "circle",
                    "normal": "transparent_color",
                    "highlight": "hilited_candidate_button_color",
                    "vertical_inset": 4,
                    "horizontal_inset": 4,
                },
                "foreground": {
                    "style": "ic@dots_horizontal",
                    "normal": "comment_text_color",
                    "padding": 10,
                },
                "action": "Menu",
                "long_press_action": "Settings",
            },
            "buttons": [
                {
                    "background": {
                        "type": "circle",
                        "normal": "transparent_color",
                        "highlight": "hilited_candidate_button_color",
                        "vertical_inset": 4,
                        "horizontal_inset": 4,
                    },
                    "foreground": {
                        "style": "ic@keyboard_close",
                        "normal": "comment_text_color",
                        "padding": 10,
                    },
                    "action": "Hide",
                },
                {
                    "background": {
                        "type": "circle",
                        "normal": "transparent_color",
                        "highlight": "hilited_candidate_button_color",
                        "vertical_inset": 4,
                        "horizontal_inset": 4,
                    },
                    "foreground": {
                        "style": "ic@clipboard",
                        "normal": "comment_text_color",
                        "padding": 10,
                    },
                    "action": "clipboard_window",
                },
                {
                    "background": {
                        "type": "circle",
                        "normal": "transparent_color",
                        "highlight": "hilited_candidate_button_color",
                        "vertical_inset": 4,
                        "horizontal_inset": 4,
                    },
                    "foreground": {
                        "style": "常用",
                        "normal": "comment_text_color",
                        "font_size": 14,
                        "padding": 8,
                    },
                    "action": "collection_window",
                },
            ],
        },
        "fallback_colors": {
            "candidate_text_color": "text_color",
        },
        "preset_color_schemes": build_color_schemes(),
        "preset_keys": build_preset_keys(),
        "preset_keyboards": build_preset_keyboards(),
    }


def check_trime_theme(doc):
    problems = []
    schemes = doc.get("preset_color_schemes") or {}
    for req in ("default", "dark"):
        if req not in schemes:
            problems.append("缺少配色方案 %s" % req)
    color_pat = re.compile(r"^0x[0-9A-Fa-f]{8}$")
    for sid, cmap in schemes.items():
        for k, v in cmap.items():
            if k in ("name", "author", "light_scheme", "dark_scheme"):
                continue
            if not isinstance(v, str) or not color_pat.match(v):
                problems.append("配色 %s.%s 格式非法: %r" % (sid, k, v))

    defined_colors = set(schemes.get("default", {}).keys()) & set(schemes.get("dark", {}).keys())
    preset_keys = doc.get("preset_keys") or {}
    keyboards = doc.get("preset_keyboards") or {}

    def valid_action_ref(ref):
        return ref in preset_keys or (len(ref) == 1 and ref.isascii() and ref.isalpha())

    # 工具栏引用检查
    tb = doc.get("tool_bar") or {}
    pb = tb.get("primary_button")
    tb_buttons = ([pb] if pb else []) + (tb.get("buttons") or [])
    for idx, btn in enumerate(tb_buttons):
        for act_key in ("action", "long_press_action"):
            act = btn.get(act_key)
            if act and not valid_action_ref(act):
                problems.append("tool_bar[%d].%s 引用了未定义的 %s" % (idx, act_key, act))
        for section, fields in (("background", ("normal", "highlight")), ("foreground", ("normal", "highlight"))):
            sec = btn.get(section) or {}
            for f in fields:
                cname = sec.get(f)
                if cname and cname not in defined_colors:
                    problems.append("tool_bar[%d].%s.%s 引用了未定义颜色 %s" % (idx, section, f, cname))

    # preset_keys 的 select 目标检查
    for kname, kdef in preset_keys.items():
        sel = kdef.get("select")
        if sel and sel != ".default" and sel not in keyboards:
            problems.append("preset_keys.%s.select 切到未定义键盘 %s" % (kname, sel))

    # 各键盘布局、宽度、引用检查
    for kb_id, kb in keyboards.items():
        default_w = float(kb.get("width", 10))
        rows = []
        cur_w = 0.0
        cur_row = []
        for k in kb.get("keys") or []:
            w = float(k.get("width", default_w if k.get("click") else 0))
            if cur_row and cur_w + w > 100.0 + 1e-6:
                rows.append((cur_w, cur_row))
                cur_w = 0.0
                cur_row = []
            cur_w += w
            cur_row.append(k)
            for ref_key in ("click", "swipe_up", "long_click"):
                ref = k.get(ref_key)
                if ref and not valid_action_ref(ref):
                    problems.append("键盘 %s 的 %s 引用了未定义按键 %s" % (kb_id, ref_key, ref))
            for pref in k.get("popup") or []:
                if not valid_action_ref(pref):
                    problems.append("键盘 %s 的 popup 引用了未定义按键 %s" % (kb_id, pref))
            for cfield in (
                "key_back_color", "hilited_key_back_color",
                "key_text_color", "hilited_key_text_color",
                "key_symbol_color", "hilited_key_symbol_color",
            ):
                cname = k.get(cfield)
                if cname and cname not in defined_colors:
                    problems.append("键盘 %s 引用了未定义颜色 %s" % (kb_id, cname))
        if cur_row:
            rows.append((cur_w, cur_row))
        if len(rows) != 4:
            problems.append("键盘 %s 行数为 %d（期望 4 行）" % (kb_id, len(rows)))
        for r_idx, (rw, _) in enumerate(rows):
            if rw > 100.0 + 1e-6 or rw < 99.0:
                problems.append("键盘 %s 第 %d 行宽度合计 %.2f（应接近 100 且不超过 100）" % (kb_id, r_idx + 1, rw))

    if problems:
        raise SystemExit("!!! Trime 主题检查没通过：\n" + "\n".join("    " + p for p in problems))


def build():
    doc = build_trime_doc()
    check_trime_theme(doc)
    header = (
        "# Trime 主题（由 skins/build_trime.py 从 spec.py 自动生成，请勿手改）\n"
        "# encoding: utf-8\n\n"
    )
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + to_yaml(doc) + "\n")
    return OUT_PATH


if __name__ == "__main__":
    out = build()
    print("已生成 %s" % out)
