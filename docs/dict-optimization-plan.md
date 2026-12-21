# 词库优化方案

现状数字见 [dict-inventory.md](dict-inventory.md)。本文只讲：改了什么、收益多少、怎么验、还剩什么没做。

## 一分钟速览

1. **问题**：`ext` + `tencent` 共 1,320,753 条权重恒为 **100**，把 `base` 的低频词压在后面。
2. **已实施**：按词长重权 **3 字 9 / 4 字 5 / ≥5 字 1**（`scripts/reweight_tail.py`），并把 ≥9 字的 6,366 条长词拆到 `rime/optional/long-terms.dict.yaml`（默认不挂载）。
3. **实测效果**：探针 259 码 —— 代表性 `random-base` 码首位 **100% 不变**，自建词 **100% 不变**，竞争码 **61%** 由长尾词让位给 `base` 词（36/59），**0 例恶化**；中文库体积 44.19 MB → **41.17 MB**。
4. **配套**：`dict_report.py`（现状报告）、`probe_rank.py`（候选排序探针）、`gen_cn_en.py`（混输编码生成）、`user_vocab_candidates.py`（用户词库回灌清单）、`validate_dicts.py`（4 条新不变量）。
5. **已部署**：Windows 小狼毫 0.17.4 —— 11 个方案成功、0 失败，`rime_ice.table.bin` 60.7 MB 重新编译，`en_full` 词典就绪。

## 实施结果

| 阶段 | 状态 | 实测 |
|---|---|---|
| P0 度量基建 | ✅ 完成 | `dict_report.py` 复现全部基线数字（13 库 / 1,884,476 行 / 跨库重复 0）；`probe_rank.py` 生成 259 码探针集并导出前后 top-5 |
| P1a 权重分层 | ✅ 完成 | 重权 1,320,753 行（ext 339,117 → 1/5/9，tencent 981,636 → 1/5/9）；两库合计缩小 **2.65 MB** |
| P1b 词频细分 | ⏸ 未做 | 环境无 `wordfreq`（可选步骤，不影响 P1a 收益） |
| P2 长词可选包 | ✅ 完成 | 6,366 条（base 5,281 / ext 978 / tencent 107）移入 `optional/`，510 KB；`deploy.py --long-terms` 可挂载 |
| P3 补词 | ⚠ 部分 | C2 完成：`cn_en` 1,201 → **1,310**（新增 57 词 / 109 行，编码可复现 1,071/1,071）；C1 工具就绪但缺 `*.userdb.txt` 导出；C3 结论修正，见下 |
| P4 校验补强 | ✅ 完成 | 4 条不变量：长尾库不得恒权重、≥9 字不得留在默认库、跨库重复必须 0、`cn_en` 编码必须可复现 |
| P5 语法模型 | ⏸ 未做 | 小狼毫 0.17.4 不带 `librime-octagram` 插件，模型 100 MB+ 且 iOS 有内存红线，风险大于当前收益 |
| P6 工程瘦身 | ⚠ 部分 | `deploy.py --minimal` 跳过 `optional/`（0.5 MB）；`easy_english` 15.3 MB **不能跳**（tiger 与 PY_c 依赖它） |

### 两处修正（原方案判断有误，已按实测改正）

- **C3「2,379 条死词」不成立**：含 `8105` 外字符的行只要有拼音列，Rime 照样能注音。
  实测 `base`/`ext` 的这类词条（1,820 / 483）拼音全部合法，真正「无拼音且含表外字」的词为 **0 条**，
  所以清理脚本跑出 0 条，`invest` 的 18 条数字词也有拼音、可正常使用。
- **P6「每次省 15.8 MB」不成立**：`easy_english.dict.yaml`（15.3 MB）是 `tiger` 的依赖，
  删掉会导致虎码方案编译失败。`--minimal` 因此只跳过 `optional/`。

## 收益与代价（已验证）

| 改动 | 量化收益 | 证据 |
|---|---|---|
| P1a 重权 | 竞争码 61%（36/59）首位由长尾词回到 `base` 词；`random-base` 120 码、`selfbuilt` 60 码、`tailonly` 20 码首位 **100% 不变**；恶化 0 | `probe_rank.py --diff` |
| P1a 重权 | 两库体积 −2.65 MB（ext −0.73 MB、tencent −1.88 MB），中文库 −3.02 MB（−6.8%） | `dict_report.py` |
| P2 长词包 | 默认挂载 −6,366 条；精确匹配 0 变化（长词码与短词共享码 0 个） | 实测 |
| P2 长词包 | 部署可选：`--long-terms` 挂载、`--minimal` 不部署 `optional/` | `deploy.py` |
| C2 混输 | `cn_en` +57 词（+9%），编码由脚本生成并校验 | `gen_cn_en.py` |
| P4 校验 | 4 条不变量；本次已修掉 2 个同类缺陷（繁体变体缺 `en_full` 依赖、孤儿 `en_words`） | 实测 |
| 部署 | 小狼毫 11 方案成功 / 0 失败；`en_full` 词典就绪；`rime_ice.table.bin` 60.7 MB | Weasel 日志 |

## 关键决策与证据

<details>
<summary>为什么是 9/5/1，而不是 30/20/10</summary>

`base` 最小权重是 1、权重 <10 有 114,360 行 —— 长尾权重不落到 10 以下仍在抢首候选。16,538 个竞争码上的离线模拟：

| 规则 | 长尾抢走首候选的码 | 被压 base 词条 |
|---|---:|---:|
| 现状（恒 100） | 3,696（22.3%） | 4,323 |
| 30 / 20 / 10 | 2,393（14.5%） | 2,841 |
| 3 / 2 / 1 | 829（5.0%） | 1,089 |
| **9 / 5 / 1（已采用）** | **1,493（9.0%）** | **1,839** |
| 全 1 | 0 | 0 |

不选全 1：会把 1,296,292 个 tail 码压成同一权重，丢掉尾部分层与后续调优空间。
模拟口径：同码同权重按文件行序，并列不计入改善。
</details>

- **探针为什么分类**：探针集刻意包含竞争码（`shadowed` 59 个），它们的首位本就该变；
  验收看 `random-base`（代表真实输入）≥90% 不变 + 恶化 0，而不是看总体不变率。
- **P2 为什么安全**：长词码与更短词共享码的有 0 个（音节数=字数），移除只影响 ≥9 音节输入。
- **P1b 为什么可选**：长尾内部同权并列只有 22,340 个码（1.7%），主要矛盾是「tail vs base」，P1a 一条规则已拿到绝大部分收益。

## 未实施与原因

| 项 | 原因 | 需要什么 |
|---|---|---|
| P1b `wordfreq` 细分 | 环境未安装 `wordfreq`，且属锦上添花 | `pip install wordfreq` 后 `reweight_tail.py --apply --wordfreq` |
| P5 语法模型 | 小狼毫 0.17.4 未带 `librime-octagram`；模型 100 MB+；iOS 键盘扩展内存红线 | 换带插件的 librime 构建 + 真机测 P50 延迟 |
| C1 用户词库回灌 | 本机只有 LevelDB 目录（`rime_ice.userdb/`），没有导出的 `*.userdb.txt` | 小狼毫托盘 →「用户词典」→「同步用户数据」（需 `sync_dir` 可写） |

## 不做

不扩词库总量；不引无词频的细胞词库；不改拼音/双拼编码；不动共享的 `rime_ice.userdb`；不在词库提交里夹带语法模型。

## 附录：脚本与口径

```bash
python3 scripts/dict_report.py                  # 现状报告（条目/体积/权重/重复/失效）
python3 scripts/probe_rank.py --gen scripts/probe_codes.tsv      # 生成探针码集
python3 scripts/probe_rank.py --top /tmp/before.tsv --root <旧快照>/rime/cn_dicts
python3 scripts/probe_rank.py --diff /tmp/before.tsv /tmp/after.tsv
python3 scripts/reweight_tail.py --check        # 校验 9/5/1
python3 scripts/split_long_terms.py             # 长词拆分（预览）
python3 scripts/gen_cn_en.py                    # 中英混输编码（预览）
python3 scripts/user_vocab_candidates.py        # 用户词库回灌清单
python3 scripts/validate_dicts.py               # 全部不变量
```

- 「唯一词」= 词条首列去重；行数差为多读音/多编码。
- 「竞争码」= 同一拼音码下同时存在 `base` 词与 `ext`/`tencent` 词。
- 「首位不变」= 同码按 (weight 降序, 词长升序, 词) 排序后的第一候选词相同。
- 排序模拟用 `base`/`ext` 自带拼音列；`tencent` 无拼音列，按 Rime 规则取 `8105` 最高频读音。