# 词库清单与现状

本文件是**仓库内实际在用的词库**的唯一清单：每层放什么、多少条、什么权重、被哪些方案挂载。
外部候选词库（搜狗细胞词库、THUOCL 等）的来源与取舍见 [dict-catalog.md](dict-catalog.md)；
优化路线与实施结果见 [dict-optimization-plan.md](dict-optimization-plan.md)。

核对日期：2026-12-21（P1a 重权 + P2 长词拆分后）。改动词库后请同步更新本文件的条目数与体积，并跑：

```bash
python3 scripts/dict_report.py      # 现状报告
python3 scripts/validate_dicts.py   # 约束校验
```

## 总览

| 层 | 位置 | 文件数 | 条目 | 体积 | 作用 |
|---|---|---:|---:|---:|---|
| 中文（默认挂载） | `rime/cn_dicts/` | 13 | 1,878,110 行 | 41.17 MB − 长词包 | 双拼、全拼、虎码反查共用 |
| 中文长词（可选） | `rime/optional/long-terms.dict.yaml` | 1 | 6,366 | 510 KB | ≥9 字机构/法律全称，默认不挂载 |
| 英文 Tier 1 | `rime/en_dicts/` `en` + `en_ext` | 2 | 48,383 唯一词（大小写不敏感） | 1.0 MB | 热词 + 前缀补全 |
| 英文 Tier 2 | `rime/en_dicts/en_full.dict.yaml` | 1 | 273,756 | 5.12 MB | 冷词 + 仅精确匹配 |
| 中英混输 | `rime/en_dicts/cn_en*.txt` | 2 | 1,310 + 1,001 | 36 KB | `cn_en` 翻译器 |
| 自定义短语 | `rime/custom_phrase*.txt` | 2 | 35 + 38 | 2.8 KB | 最高优先级 |
| 其他方案自带 | `rime/*.dict.yaml` | 6 | — | 20.9 MB | 虎码、英文方案、部件拆字 |

- 默认挂载的中文 13 库共 **1,884,476 行 / 1,869,697 唯一词**（含 `8105` 的 8,607 行），
  与 `optional/long-terms`（6,366 条）合计后即全部词条。
- 行数与唯一词之差 14,779 行是多音字/多编码的同词重复行。
- 英文三库共 323,044 行，去重后 **322,139 个唯一词**；`en_full` 与 Tier 1 **大小写不敏感零重叠**。

```mermaid
flowchart LR
  subgraph CN["中文 41.17 MB / 188 万行"]
    Z[自建层<br/>auto modern brands dev<br/>3,580 条 · 权重 ≥3000]
    B[base 537,283]
    E[ext 338,139<br/>权重 1/5/9]
    T[tencent 981,529<br/>权重 1/5/9]
    O[others web-slang<br/>invest c_finance c_stock<br/>15,338]
    Z --> B --> E --> T --> O
  end
  CN --> D1[rime_ice.dict.yaml]
  OPT["optional/long-terms<br/>6,366 条 · 默认不挂载"] -.-> D1
  D1 --> S[双拼 / 全拼 / 虎码反查]
  T1["en + en_ext<br/>48,383 · 前缀补全"] --> M[melt_eng]
  T2["en_full<br/>273,756 · 精确匹配"] --> F[en_full 方案]
  M --> S
  F --> S
```

## 一、中文词库（`rime/cn_dicts/`）

`rime/rime_ice.dict.yaml` 的 `import_tables` 顺序即优先级：重复词条**先出现的权重生效**。自建层全部排在 `base` 之前，用于提权并补新词。

| 文件 | 条目 | 体积 | 权重 | 说明 |
|---|---:|---:|---|---|
| `8105.dict.yaml` | 8,607 | 111 KB | 字频 | 《通用规范汉字表》字表，方案的字表来源，音节合法性基准 |
| `auto.dict.yaml` | 982 | 27 KB | ≥3000 | 自建：汽车/新能源，品牌车型、三电、智驾、保养 |
| `modern.dict.yaml` | 663 | 17 KB | ≥3000 | 自建：摄影修图、社交消费、电商、职场、数码生活 2–4 字新词 |
| `brands.dict.yaml` | 1,266 | 32 KB | ≥3000 | 自建：3C 外设、桌搭、音频摄影、户外露营骑行、AI 互联网、茶饮商超家电 |
| `dev.dict.yaml` | 669 | 20 KB | ≥3000 | 自建：架构并发、数据库存储、前端工程化、运维安全、大模型工程 |
| `base.dict.yaml` | 537,283 | 15.43 MB | 1 – 19,260,817 | 雾凇基础词库（华宇野风 + THUOCL + 腾讯词向量补两字词） |
| `ext.dict.yaml` | 338,139 | 10.66 MB | 1 / 5 / 9 | 三字及以上扩展词，按词长分级（P1a 重权） |
| `tencent.dict.yaml` | 981,529 | 14.68 MB | 1 / 5 / 9 | 腾讯词向量三字以上词，已清黄赌与错别字（P1a 重权） |
| `others.dict.yaml` | 883 | 16 KB | 1000 | 杂项，按需启用 |
| `web-slang.dict.yaml` | 351 | 8 KB | 无 | 网络用语（Wikipedia web-slang），靠字表自动注音 |
| `invest.dict.yaml` | 273 | 6 KB | 无 | 自建：A 股/美股/港股/全球市场，带拼音 |
| `c_finance.dict.yaml` | 12,236 | 160 KB | 无 | 搜狗细胞词库（2014），靠字表自动注音 |
| `c_stock.dict.yaml` | 1,595 | 18 KB | 无 | 搜狗股票基金公司名（2014） |
| `optional/long-terms.dict.yaml` | 6,366 | 510 KB | 1 | ≥9 字长词（base 5,281 / ext 978 / tencent 107），**默认不挂载** |

**长词分级规则（P1a）**：`ext`/`tencent` 的权重不再恒为 100，而是 3 字 9 / 4 字 5 / ≥5 字 1。
原因与效果：`base` 最小权重是 1，长尾词必须落到同一量级才让位给真实词；离线探针显示
random-base 码首位 100% 不变、竞争码 61% 由长尾词让位给 `base` 词、0 例反向。

### 自建层实际增益

「覆盖」指该词在 `base` 中已存在，自建层的 `max(base, 3000)` 只负责提权；「新增」才是净增词条。

| 词库 | 条目 | 覆盖 base（提权） | 净新增 | 典型新增 |
|---|---:|---:|---:|---|
| `auto` | 982 | 551 | 431 | 腾势、方程豹、智界、鸿蒙智行、赛力斯 |
| `modern` | 663 | 392 | 271 | 返图、约拍、追焦、胶片模拟、氛围感 |
| `brands` | 1,266 | 458 | 808 | 酷态科、闪极、安克、倍思、机械革命 |
| `dev` | 669 | 351 | 318 | 可观测性、火焰图、内存池、竞态条件、悬垂指针 |
| **合计** | **3,580** | **1,752** | **1,828** | — |

## 二、英文双层

Tier 1 负责「打字时越打越有」的补全，Tier 2 负责冷词精确查表；两层靠 `initial_quality` 区分先后，**不靠权重**（两者量纲不同）。

| 词库 | 条目 | 体积 | 权重范围 | 补全 | 大小写 | 挂载 |
|---|---:|---:|---|---|---|---|
| `en_dicts/en.dict.yaml` | 46,423 | 963 KB | 10 – 5.37×10⁷（p50 1,380） | 开 | 含 2,873 条大写专名 | Tier 1 |
| `en_dicts/en_ext.dict.yaml` | 2,617 唯一（2,865 行） | 57 KB | 1 – 151,356（仅 467 条显式权重） | 开 | 含 2,606 条大写/符号词 | Tier 1，排在 `en` 之前 |
| `en_dicts/en_full.dict.yaml` | 273,756 | 5.12 MB | 1 – 389（p50 24，排名量级） | 关 | 全小写 | Tier 2 |

- 入口：`rime/melt_eng.dict.yaml`（`en_ext` → `en`）、`rime/en_full.dict.yaml`（`en_full`）。
- Tier 1 去重后 48,383 个词（`en` 与 `en_ext` 有 655 个大小写不敏感重复，`en_ext` 内部另有 2 对大小写变体；部署时 `duplicate word definition` 告警可忽略）。
- Tier 2 与 Tier 1 大小写不敏感**零重叠**，`scripts/validate_dicts.py` 会校验这条不变量。
- `en_full.schema.yaml` 只做两件事：3 条大小写派生规则 + `enable_completion: false`，避免 27 万词的前缀状态爆炸。

## 三、中英混输与自定义短语

| 文件 | 条目 | 消费方 | 说明 |
|---|---:|---|---|
| `en_dicts/cn_en_double_pinyin.txt` | 1,310 | `cn_en`（双拼/繁体三变体/全拼） | `词<Tab>自然码双拼`，带字母/数字的中英混输词；由 `scripts/gen_cn_en.py` 生成编码 |
| `en_dicts/cn_en.txt` | 1,001 | `cn_en`（全拼） | 同上，全拼编码 |
| `custom_phrase.txt` | 35 | `custom_phrase`（全拼） | `词<Tab>编码<Tab>权重`，`initial_quality: 99` 最高优先 |
| `custom_phrase_double.txt` | 38 | `custom_phrase`（双拼） | 同上 |

`cn_en_double_pinyin.txt` 头部约定：`# 此行之后不能写注释`，注释必须在表头区。
每条通常写两行（保留原样大小写 + 全小写），`scripts/validate_dicts.py` 会用 8105 字表 + 自然码映射复算编码。

## 四、方案接线矩阵

| 方案 | 中文词库 | 英文 Tier 1 | 英文 Tier 2 | 其他 |
|---|---|---|---|---|
| `double_pinyin`（默认） | `rime_ice`，`prism: double_pinyin` | `melt_eng` 1.1 | `en_full` 0.9 | `cn_en` 0.5、`radical_lookup` |
| `double_pinyin_trad` / `_hk` / `_tw` | 同上（`__include` 全量继承，只 patch 开关与 OpenCC） | 继承 | 继承 | `trad_commit_processor` 上屏时转繁，候选保持简体 |
| `rime_ice`（全拼） | `rime_ice` | `melt_eng` 1.1 | `en_full` 0.9 | 同时作为双拼/繁体/虎码反查的词库来源 |
| `tiger`（虎码） | `tiger.extended`，反查借 `rime_ice` | `english_auto` −1 | `english_auto_more` −2 | `easy_english`（`'` 临时英文）、`hyphen_translator` |
| `melt_eng` / `easy_english` | — | 自身 | — | 独立英文方案 |
| `en_full` | — | — | 自身 | 只作依赖被借用，不进 `default.yaml` 方案列表 |

**关键约束**：被借用的方案必须写进 `schema/dependencies`，否则它的 prism 不会被编译，翻译器查不到词。
`en_full` 目前出现在 `double_pinyin`、`double_pinyin_{trad,hk,tw}`、`rime_ice`、`tiger` 的 `dependencies` 里。

## 五、体积与部署开销

| 项 | 体积 |
|---|---:|
| `rime/cn_dicts/` | 41.17 MB |
| `rime/optional/`（默认不部署内容） | 510 KB |
| `rime/en_dicts/` | 6.15 MB |
| 虎码与英文方案自带词库（`easy_english` 15.3 MB + `stroke` 2.4 MB + `radical_pinyin` 1.85 MB + `tiger` 1.26 MB 等） | 20.9 MB |
| `rime/` 全目录 | 74 MB |

`scripts/deploy.py` 整目录同步、逐文件比对，只复制变化的文件。中文库改动后的部署耗时主要来自
`rime_ice.table.bin` 的重新编译（约 60 MB，Windows 小狼毫实测 30 秒左右）。

## 六、维护规则

- **加词位置**
  - 现代高频日常词 → `cn_dicts/modern.dict.yaml`
  - 品牌/垂类 → `cn_dicts/brands.dict.yaml`
  - 计算机开发/AI → `cn_dicts/dev.dict.yaml`
  - 汽车 → `cn_dicts/auto.dict.yaml`
  - 某品类超过数千条 → 新建 `cn_dicts/<category>.dict.yaml` 并挂到 `rime_ice.dict.yaml` 的 `base` 之前
  - 带字母或数字 → `en_dicts/cn_en_double_pinyin.txt`（用 `scripts/gen_cn_en.py` 生成编码）或 `custom_phrase*.txt`，**不能进 `cn_dicts`**（单字母会被当音节，挡住末尾声母联想，见提交 `4022a34`）
  - 英文常用词/缩写/品牌（需要准确大小写）→ `en_dicts/en_ext.dict.yaml`
  - 冷门纯字母词 → `en_dicts/en_full.dict.yaml`，须与 `en` / `en_ext` 保持大小写不敏感零重叠
  - ≥9 字长词 → `optional/long-terms.dict.yaml`（默认不挂载，需要时 `deploy.py --long-terms`）
- **权重**：自建中文层统一 `max(base 原权重, 3000)`；`ext`/`tencent` 一律由 `scripts/reweight_tail.py` 按 9/5/1 生成，不要手改。
- **纯汉字约束**：`cn_dicts/` 下自建库只允许 ≥2 字的纯汉字词，音节必须在 `8105.dict.yaml` 的合法音节集内。
- **脚本**
  - `scripts/dict_report.py` 现状报告；`scripts/probe_rank.py` 候选排序探针（改动前后对比）
  - `scripts/reweight_tail.py` 长尾重权；`scripts/split_long_terms.py` 拆长词
  - `scripts/gen_cn_en.py` 生成中英混输编码；`scripts/user_vocab_candidates.py` 用户词库回灌清单
  - `scripts/validate_dicts.py` 结构与不变量校验（改完必跑）
- **更新本文件**：条目数与体积变化后同步更新上面的表格；优化顺序见 [dict-optimization-plan.md](dict-optimization-plan.md)。

## 七、已知边界

- `en_full` 全部小写，只靠 3 条派生规则 → 只能匹配全小写、首字母大写、全大写三种形态；`iPhone`、`GitHub`、`YouTube` 这类混合大小写词只存在于 `en_ext`。
- Tier 1 与 Tier 2 权重不同量纲，跨层顺序完全由 `initial_quality`（1.1 / 0.9）决定，调权重不会改变层级关系。
- `c_finance` / `c_stock` 无权重、无拼音列，依赖字表自动注音，候选位置天然靠后。
- **含 `8105` 外字符 ≠ 失效**：只要该行带拼音列，Rime 照样能用（`base`/`ext` 各 1,820 / 483 条即属此类）；真正无法注音的只有「无拼音列且含表外字」的词，当前为 **0 条**。
- ≥9 字词条已全部移入 `optional/`；`rime_ice.table.bin` 约 60 MB，删减词条前先确认不在 `custom_phrase` 或用户词库里。