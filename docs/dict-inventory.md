# 词库清单与现状

本文件是**仓库内实际在用的词库**的唯一清单：每层放什么、多少条、什么权重、被哪些方案挂载。
外部候选词库（搜狗细胞词库、THUOCL 等）的来源与取舍见 [dict-catalog.md](dict-catalog.md)。

核对日期：2026-12-21。改动词库后请同步更新本文件的条目数与体积，并跑 `python3 scripts/validate_dicts.py`。

## 总览

| 层 | 位置 | 文件数 | 条目 | 体积 | 作用 |
|---|---|---:|---:|---:|---|
| 中文 | `rime/cn_dicts/` | 13 | 1,890,842 行 / 1,876,053 唯一词 | 44.19 MB | 双拼、全拼、虎码反查共用 |
| 英文 Tier 1 | `rime/en_dicts/` `en` + `en_ext` | 2 | 48,383 唯一词（大小写不敏感） | 1.0 MB | 热词 + 前缀补全 |
| 英文 Tier 2 | `rime/en_dicts/en_full.dict.yaml` | 1 | 273,756 | 5.12 MB | 冷词 + 仅精确匹配 |
| 中英混输 | `rime/en_dicts/cn_en*.txt` | 2 | 1,201 + 1,001 | 34 KB | `cn_en` 翻译器 |
| 自定义短语 | `rime/custom_phrase*.txt` | 2 | 35 + 38 | 2.8 KB | 最高优先级 |
| 其他方案自带 | `rime/*.dict.yaml` | 6 | — | 20.9 MB | 虎码、英文方案、部件拆字 |

- 中文行数与唯一词之差 14,789 行是多音字/多编码的同词重复行。
- 英文三库共 323,044 行，去重后 **322,139 个唯一词**；`en_full` 与 Tier 1 **大小写不敏感零重叠**。

```mermaid
flowchart LR
  subgraph CN["中文 44.19 MB / 189 万行"]
    Z[自建层<br/>auto modern brands dev<br/>3,580 条 · 权重 ≥3000]
    B[base 542,564]
    E[ext 339,117]
    T[tencent 981,636]
    O[others web-slang<br/>invest c_finance c_stock<br/>15,338]
    Z --> B --> E --> T --> O
  end
  CN --> D1[rime_ice.dict.yaml]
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
| `base.dict.yaml` | 542,564 | 15.9 MB | 真实词频 | 雾凇基础词库（华宇野风 + THUOCL + 腾讯词向量补两字词） |
| `ext.dict.yaml` | 339,117 | 11.4 MB | 真实词频 | 三字及以上扩展词 |
| `tencent.dict.yaml` | 981,636 | 16.6 MB | 真实词频 | 腾讯词向量三字以上词，已清黄赌与错别字 |
| `others.dict.yaml` | 883 | 16 KB | 混合 | 杂项，按需启用 |
| `web-slang.dict.yaml` | 351 | 8 KB | 混合 | 网络用语（Wikipedia web-slang） |
| `invest.dict.yaml` | 273 | 6 KB | 有 | 自建：A 股/美股/港股/全球市场 |
| `c_finance.dict.yaml` | 12,236 | 160 KB | 无 | 搜狗细胞词库（2014），靠字表自动注音，排在常用词后 |
| `c_stock.dict.yaml` | 1,595 | 18 KB | 无 | 搜狗股票基金公司名（2014） |

### 自建层实际增益

「覆盖」指该词在 `base` 中已存在，自建层的 `max(base, 3000)` 只负责提权；「新增」才是净增词条。

| 词库 | 条目 | 覆盖 base（提权） | 净新增 | 典型新增 |
|---|---:|---:|---:|---|
| `auto` | 982 | 551 | 431 | 腾势、方程豹、智界、鸿蒙智行、赛力斯 |
| `modern` | 663 | 392 | 271 | 返图、约拍、追焦、胶片模拟、氛围感 |
| `brands` | 1,266 | 458 | 808 | 酷态科、闪极、安克、倍思、机械革命 |
| `dev` | 669 | 351 | 318 | 可观测性、火焰图、内存池、竞态条件、悬垂指针 |
| **合计** | **3,580** | **1,752** | **1,828** | — |

多数「覆盖」项是 base 里权重已相同的词（如 `吉利 90210`、`荣耀 76680`），实际提权只发生在 base 权重 <3000 的条目上（如 `领克 1`、`蔚来 2`、`生图 7`、`绿联 777`）。

## 二、英文双层

Tier 1 负责「打字时越打越有」的补全，Tier 2 负责冷词精确查表；两层靠 `initial_quality` 区分先后，**不靠权重**（两者量纲不同）。

| 词库 | 条目 | 体积 | 权重范围 | 补全 | 大小写 | 挂载 |
|---|---:|---:|---|---|---|---|
| `en_dicts/en.dict.yaml` | 46,423 | 963 KB | 10 – 5.37×10⁷（p50 1,380） | 开 | 含 2,873 条大写专名 | Tier 1 |
| `en_dicts/en_ext.dict.yaml` | 2,617 唯一（2,865 行） | 57 KB | 1 – 151,356（仅 467 条显式权重） | 开 | 含 2,606 条大写/符号词 | Tier 1，排在 `en` 之前 |
| `en_dicts/en_full.dict.yaml` | 273,756 | 5.12 MB | 1 – 389（p50 24，排名量级） | 关 | 全小写 | Tier 2 |

- 入口：`rime/melt_eng.dict.yaml`（`en_ext` → `en`）、`rime/en_full.dict.yaml`（`en_full`）。
- Tier 1 去重后 48,383 个词（`en` 与 `en_ext` 有 655 个大小写不敏感重复，`en_ext` 内部另有 2 对大小写变体 `ABCD/abcd`、`DoS/DOS`；部署时 `duplicate word definition` 告警可忽略）。
- Tier 2 与 Tier 1 大小写不敏感**零重叠**，`scripts/validate_dicts.py` 会校验这条不变量。
- `en_full.schema.yaml` 只做两件事：3 条大小写派生规则 + `enable_completion: false`，避免 27 万词的前缀状态爆炸。
- 权重语义：Tier 1 是 `wordfreq` 真实词频；Tier 2 是词频排名序号，仅用于层内排序，81,669 条同为权重 1。

## 三、中英混输与自定义短语

| 文件 | 条目 | 消费方 | 说明 |
|---|---:|---|---|
| `en_dicts/cn_en_double_pinyin.txt` | 1,201 | `cn_en`（双拼/繁体三变体/全拼） | `词<Tab>自然码双拼`，带字母/数字的中英混输词（`form-item`、`iPhone`）集中在这里 |
| `en_dicts/cn_en.txt` | 1,001 | `cn_en`（全拼） | 同上，全拼编码 |
| `custom_phrase.txt` | 35 | `custom_phrase`（全拼） | `词<Tab>编码<Tab>权重`，`initial_quality: 99` 最高优先 |
| `custom_phrase_double.txt` | 38 | `custom_phrase`（双拼） | 同上 |

`cn_en*.txt` 头部约定：`# 此行之后不能写注释`，注释必须在表头区。

## 四、方案接线矩阵

| 方案 | 中文词库 | 英文 Tier 1 | 英文 Tier 2 | 其他 |
|---|---|---|---|---|
| `double_pinyin`（默认） | `rime_ice`，`prism: double_pinyin` | `melt_eng` 1.1 | `en_full` 0.9 | `cn_en` 0.5、`radical_lookup` |
| `double_pinyin_trad` / `_hk` / `_tw` | 同上（`__include` 全量继承，只 patch 开关与 OpenCC） | 继承 | 继承 | `trad_commit_processor` 上屏时转繁，候选保持简体 |
| `rime_ice`（全拼） | `rime_ice` | `melt_eng` 1.1 | `en_full` 0.9 | 同时作为双拼/繁体/虎码反查的词库来源 |
| `tiger`（虎码） | `tiger.extended`，反查借 `rime_ice` | `english_auto` −1 | `english_auto_more` −2 | `easy_english`（`'` 临时英文）、`hyphen_translator` |
| `melt_eng` / `easy_english` | — | 自身 | — | 独立英文方案 |
| `en_full` | — | — | 自身 | 只作依赖被借用，不进 `default.yaml` 方案列表 |

**关键约束**：被借用的方案必须写进 `schema/dependencies`，否则它的 prism 不会被编译，翻译器查不到词。`en_full` 目前出现在 `double_pinyin`、`double_pinyin_{trad,hk,tw}`、`rime_ice`、`tiger` 的 `dependencies` 里；新增借用方时一并补上。

## 五、体积与部署开销

| 项 | 体积 |
|---|---:|
| `rime/cn_dicts/` | 44.19 MB |
| `rime/en_dicts/` | 6.15 MB |
| 虎码与英文方案自带词库（`easy_english` 15.3 MB + `stroke` 2.4 MB + `radical_pinyin` 1.85 MB + `tiger` 1.26 MB 等） | 20.9 MB |
| `rime/` 全目录（部署时复制到各平台） | 76 MB |

`scripts/deploy.py` 整目录复制，只排除 `build/`、`sync/` 与 `.DS_Store`，因此每次同步传输约 76 MB；中文库改动的部署耗时主要来自 `tencent`（98 万条）的重新编译。

## 六、维护规则

- **加词位置**
  - 现代高频日常词 → `cn_dicts/modern.dict.yaml`
  - 品牌/垂类 → `cn_dicts/brands.dict.yaml`
  - 计算机开发/AI → `cn_dicts/dev.dict.yaml`
  - 汽车 → `cn_dicts/auto.dict.yaml`
  - 某品类超过数千条 → 新建 `cn_dicts/<category>.dict.yaml` 并挂到 `rime_ice.dict.yaml` 的 `base` 之前
  - 带字母或数字 → `en_dicts/cn_en_double_pinyin.txt`（双拼码）或 `custom_phrase*.txt`，**不能进 `cn_dicts`**（单字母会被当音节，挡住末尾声母联想，见提交 `4022a34`）
  - 英文常用词/缩写/品牌（需要准确大小写）→ `en_dicts/en_ext.dict.yaml`
  - 冷门纯字母词 → `en_dicts/en_full.dict.yaml`，须与 `en` / `en_ext` 保持大小写不敏感零重叠
- **权重**：自建中文层统一 `max(base 原权重, 3000)`，保证进首屏又不压低既有高频词；重点核对多音字（`重/行/调/壳/血/率/乐/背`）。
- **纯汉字约束**：`cn_dicts/` 下自建库只允许 ≥2 字的纯汉字词，音节必须在 `8105.dict.yaml` 的合法音节集内。
- **校验**：改完跑 `python3 scripts/validate_dicts.py`（结构、重复、大小写重叠、文件体积），再 `python3 scripts/deploy.py`。
- **更新本文件**：条目数与体积变化后同步更新上面的表格。
- **优化顺序**：改权重、拆长词包、补词、加校验的顺序与验收门见 [dict-optimization-plan.md](dict-optimization-plan.md)。

## 七、已知边界

- `en_full` 全部小写，只靠 3 条派生规则 → 只能匹配全小写、首字母大写、全大写三种形态；`iPhone`、`GitHub`、`YouTube` 这类混合大小写词只存在于 `en_ext`。
- Tier 1 与 Tier 2 权重不同量纲，跨层顺序完全由 `initial_quality`（1.1 / 0.9）决定，调权重不会改变层级关系。
- `c_finance` / `c_stock` 无权重、无注音，依赖字表自动注音，候选位置天然靠后。
- 中文库 189 万行会让首次部署偏慢（`tencent` 单库就 98 万条），删减冷门词前先确认不在 `custom_phrase` 或用户词库里。