#!/usr/bin/env python3
"""扩充中英混输词库（cn_en_double_pinyin.txt）：用 8105 字表 + 自然码映射自动生成编码。

用法:
    python3 scripts/gen_cn_en.py            # 预览
    python3 scripts/gen_cn_en.py --apply    # 追加到 en_dicts/cn_en_double_pinyin.txt

只收录「中文 + ASCII 字母」的词，含多音字、数字或表外字符的词自动跳过，
因此不会引入编码错误。编码同时写原样大小写与全小写两行，与现有文件约定一致。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictlib import EN_DIR, CharTable  # noqa: E402

# 候选词：常见中英混输（技术 / 办公 / 电商）。脚本会自动过滤多音字与表外字符。
CANDIDATES = """
API接口 API文档 API网关 API密钥 API令牌 SDK包 SDK版本 SDK接口
UI设计 UI界面 UI交互 UI组件 UX设计 UX体验 UX研究
SQL注入 SQL语句 SQL优化 SQL查询 HTTP请求 HTTP响应 HTTP接口 HTTP状态码
JSON格式 JSON解析 JSON文件 URL链接 URL参数 URL编码 HTML页面 HTML标签
CSS样式 JS脚本 Web应用 Web服务 Web端 App版本 App端
iOS版本 Android版本 macOS系统 Linux内核 Linux命令
Docker镜像 Docker容器 Docker部署 Redis缓存 MySQL数据库 Nginx配置
Git提交 Git分支 Git仓库 GitHub仓库 GitLab仓库
CPU占用 GPU显存 SSD硬盘 USB接口 HDMI线 Wi-Fi密码
AI模型 AI训练 AI推理 LLM应用 Token过期 Cookie失效
Bug修复 Bug报告 Bug复现 KPI指标 OKR目标 ROI分析 GMV数据 SKU编码 MVP版本
PR评审 Issue跟踪 Type-C接口 PDF文件 Excel表格 Word文档 PPT模板
Markdown语法 Excel函数 微信支付 支付宝SDK 钉钉机器人
云服务器 容器编排 灰度发布 链路追踪 埋点数据 数据看板
""".split()


def existing(path):
    words = set()
    in_body = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if not in_body:
            if "此行之后不能写注释" in line:
                in_body = True
            continue
        if line:
            words.add(line.split("\t")[0])
    return words


def main():
    ap = argparse.ArgumentParser(description="扩充中英混输词库")
    ap.add_argument("--apply", action="store_true", help="追加写入（默认只预览）")
    args = ap.parse_args()

    table = CharTable()
    path = EN_DIR / "cn_en_double_pinyin.txt"
    known = existing(path)
    added, skipped = [], []
    for word in dict.fromkeys(CANDIDATES):
        if word in known:
            skipped.append((word, "已存在"))
            continue
        if any(ch in table.polyphonic for ch in word) or any(ch.isdigit() for ch in word):
            skipped.append((word, "多音字/数字"))
            continue
        if not table.codes(word):
            skipped.append((word, "含表外字符"))
            continue
        # 中文部分取主编码，拉丁字母保持词中大小写（"API接口" 的 API 保留大写）；
        # 连字符等不在字母表里的字符不进编码（与 dictlib.codes 一致）
        cased = "".join(
            table.code_of(ch) if ch in table.best else ("" if ch in table.drop else ch)
            for ch in word
        )
        rows = [f"{word}\t{cased}"]
        if cased.lower() != cased:
            rows.append(f"{word}\t{cased.lower()}")
        added.append(rows)

    print(f"候选 {len(list(dict.fromkeys(CANDIDATES)))} 个：新增 {len(added)}，跳过 {len(skipped)}")
    for word, why in skipped[:12]:
        print(f"  跳过 {word}（{why}）")
    for rows in added[:6]:
        print("  +", " / ".join(rows))

    if args.apply:
        text = path.read_text(encoding="utf-8")
        if not text.endswith("\n"):
            text += "\n"
        text += "".join("\n".join(rows) + "\n" for rows in added)
        path.write_text(text, encoding="utf-8")
        print(f"已追加 {sum(len(r) for r in added)} 行")


if __name__ == "__main__":
    main()