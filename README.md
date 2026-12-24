# 我的 Rime 配置

基于 [雾凇拼音](https://github.com/iDvel/rime-ice)，整合虎码形码，支持全平台同步使用。

## 输入方案

| 方案 | 说明 |
|------|------|
| 虎码单字 (`tiger`) | 虎码形码，纯单字模式 |
| 自然码双拼 (`double_pinyin`) | 自然码双拼，词库基于雾凇拼音 |
| 雾凇全拼 (`rime_ice`) | 雾凇全拼（与自然码双拼共用 `rime_ice` 词库与用户词典） |
| 自然码双拼·繁 / ·港 / ·台 (`double_pinyin_trad` / `_hk` / `_tw`) | 打简出繁：通用繁体 / 港澳繁体 / 台湾繁体（含用词转换），用 Ctrl+` 方案选单切换 |

在虎码方案中：
- 按 `` ` `` 键（移动端长按逗号键）可切换为**自然码双拼反查**（基于 `script_translator`），支持词库外多音节连续组词（如 `` `kutlke `` → 酷态科），单字显示全部虎码编码、词组逐字注释最短虎码编码，并与自然码双拼共享 `rime_ice.userdb` 用户词典。
- 按 `]` 键（移动端长按逗号键）可**重复上屏上一个字**（`historyDM3`）。
- 中文状态下支持直接输入带连字符的英文串（如 `form-item`、`el-button`、`v-model`、`utf-8`、`Form-Item`），空格即可整串上屏；`-` 键仅在已翻页（`when: paging`）时用于上一页。

## 平台支持

| 平台 | 前端 | 前端配置文件 |
|------|------|-------------|
| macOS | 鼠须管 (Squirrel) | `squirrel.yaml` |
| Windows | 小狼毫 (Weasel) | `weasel.yaml` |
| Linux | ibus-rime | — |
| iOS | 元书输入法 | `yuanshu.yaml` |
| Android | [ZrmTigerGo（自然码 + 虎码）](https://github.com/InsHomePgup/ZrmTigerGo) | `myrime.trime.yaml`（内嵌进 APK，装完即用） |

所有 schema、词典、Lua 脚本、OpenCC 文件全平台通用，各平台前端配置文件互不干扰。

Android 端不走桌面端的 `scripts/deploy.py` / `scripts/deploy.sh` 这套流程：本仓库以 git submodule 的形式接入个人定制版
[InsHomePgup/ZrmTigerGo](https://github.com/InsHomePgup/ZrmTigerGo)，随 APK 一起编译打包。改了配置后，
在 ZrmTigerGo 仓库执行 `git submodule update --remote` 并用 `release-it` 发版推 tag，GitHub Actions 会自动出新 APK，
发布在 [ZrmTigerGo 仓库的 Releases 页面](https://github.com/InsHomePgup/ZrmTigerGo/releases)。仅供个人
使用，不是公开发布的输入法应用。

---

## 安装 / 部署

### macOS（鼠须管）

```bash
git clone https://github.com/InsHomePgup/MyRimeConfig.git
cd MyRimeConfig
python3 scripts/deploy.py      # 或 ./scripts/deploy.sh
```

支持 `python3 scripts/deploy.py --dry-run` 预览变更。脚本会自动同步到 `~/Library/Rime/` 并触发重新部署。

如未自动部署，点击菜单栏鼠须管图标 → **重新部署**。

> **字体**：鼠须管皮肤 `mac_light` / `mac_dark` 用的是 Maple Mono（英文）+ MiSans（中文），需要先装到系统里，否则会退回系统默认字体。
> - Maple Mono：`brew install --cask font-maple-mono`（开源 OFL）
> - MiSans：从 [小米官网](https://hyperos.mi.com/font) 下载，双击 `MiSans-Regular.ttf` 安装。MiSans 的授权不允许再分发，所以字体文件不放进本仓库。

### Linux（ibus-rime）

```bash
git clone https://github.com/InsHomePgup/MyRimeConfig.git
cd MyRimeConfig
python3 scripts/deploy.py linux-ibus   # 或 ./scripts/deploy.sh linux-ibus
```

脚本同步到 `~/.config/ibus/rime/` 并执行 `ibus restart`（ibus-rime 启动时会重新部署有变动的文件）。

如果用的是 fcitx5-rime，执行 `python3 scripts/deploy.py linux-fcitx5`（或 `./scripts/deploy.sh linux-fcitx5`），同步到 `~/.local/share/fcitx5/rime/` 并执行 `fcitx5-remote -r`。
不带参数时脚本会自动判断（fcitx5 在运行就用 fcitx5，否则用 ibus）。不确定自己用的是哪个，可以执行：

```bash
pgrep -a 'fcitx5|ibus-daemon'
```

若部署后没有生效，手动触发 Rime 重新部署：右键托盘图标 → **部署**，或：

```bash
rm -rf ~/.config/ibus/rime/build && ibus restart
```

### Windows（小狼毫）

**前置条件**（新装的 Windows 先准备好）：

- [小狼毫](https://rime.im/download/)
- Python 3（用 `scripts/deploy.py`，PowerShell / CMD 直接跑，无需 Git Bash）或 [Git for Windows](https://git-scm.com/download/win)（在 Git Bash 里跑 `scripts/deploy.sh`）
- 字体：`weasel.yaml` 用的是 Maple Mono（英文）+ MiSans（中文），没装会退回其他字体，但不影响部署。
  - Maple Mono：从 [GitHub Releases](https://github.com/subframe7536/maple-font/releases) 下载安装（开源 OFL）
  - MiSans：从 [小米官网](https://hyperos.mi.com/font) 下载安装

**部署**：在 PowerShell / CMD 中执行：

```powershell
git clone https://github.com/InsHomePgup/MyRimeConfig.git
cd MyRimeConfig
python scripts/deploy.py           # 支持 --dry-run 预览变更
```

或使用 Git Bash 执行 `./scripts/deploy.sh`（Git Bash 没有 rsync 时会改用 tar 复制，只覆盖不删除旧文件）。

`scripts/deploy.py` 会将配置同步到 `%APPDATA%\Rime\`（同时清理仓库已删除的旧文件），并调用 `WeaselDeployer.exe /deploy` 重新部署；找不到小狼毫安装目录时，请右键系统托盘小狼毫图标 → **重新部署**。

部署是否成功看 `%TEMP%\rime.weasel\` 下的日志，出现 `finished updating schemas: N success, 0 failure` 即可。

### iOS（元书输入法）

在元书里打开 **WiFi 传输**，记下页面上显示的地址，然后在电脑上运行（电脑和手机要在同一个局域网）：

```bash
python3 scripts/deploy-yuanshu.py 192.168.x.x            # 地址换成 WiFi 传输页面上显示的
python3 scripts/deploy-yuanshu.py 192.168.x.x --dry-run  # 只看要传哪些文件
python3 scripts/deploy-yuanshu.py 192.168.x.x --prune    # 顺带删掉已从仓库移除的文件（如废弃词库）
```

脚本只用 Python 标准库，macOS、Linux、Windows、WSL 都能跑。它会：

1. 比对仓库里已跟踪的配置文件和手机 `RimeUserData/` 里的同名文件，只上传有变化的。手机上的用户词库、`user.yaml`、`installation.yaml` 不会被动到；手机上多出来的文件只列出来，不会删除。
2. 把电脑同步目录里各设备导出的用户词库快照（`*.userdb.txt`）传到手机的 `RimeUserData/sync/<设备名>/`，见下面的[用户词库同步](#用户词库同步各设备学到的词)。同步目录默认从本机 Rime 的 `installation.yaml` 读 `sync_dir`；也可以用 `--sync-dir` 指定，或用 `--no-userdb` 跳过。在 WSL 里看不到 Google Drive 的盘符，脚本会借 PowerShell 复制快照。

传完后在元书里先点**重新部署**，再点**同步**，把电脑学到的词合并进来。也可以手动在 WiFi 传输页面上传文件，效果一样。

**移动端统一键盘皮肤**：`skins/spec.py` 维护统一的键盘布局、配色与尺寸规格：
- `skins/build.py` 生成 iOS 元书皮肤 `MyRime`：字母键不绑划动、点击区域铺满整个格子、开启边缘按键区域扩展，不容易误触；底行是 `123` / 逗号（上划句号，长按单行弹出包含重复上屏符号 `]` 与反查符号 `` ` `` 的 7 键面板）/ 空格 / 中英 / 回车，Emoji 用系统自带键盘。
- `skins/build_trime.py` 基于同一套规格生成 Android `ZrmTigerGo` 默认主题 `rime/myrime.trime.yaml`（纯色深浅模式，无液态玻璃，布局与交互和 iOS 元书保持一致）。

加 `--skin` 会生成元书皮肤并传到手机的 `Skins/MyRime/`，然后在元书的键盘皮肤里选中它：

```bash
python3 scripts/deploy-yuanshu.py 192.168.x.x --skin
python3 skins/demo.py   # 在电脑上画预览图到 skins/build/（需要 Pillow）
```

键盘字体在元书的「键盘字体」里设置，皮肤不带字体。生成结果在 `skins/build/`，不提交；里面的 `MyRime.cskin` 也可以隔空投送到手机导入。目前只做了 iPhone 竖屏，横屏和 iPad 暂时沿用竖屏布局。设计目标、代码结构和元书的坑见 [skins/README.md](skins/README.md)。

注意：`scripts/deploy-yuanshu.py` 默认通过 WiFi **单向**把电脑上的快照推送到元书；如果需要 iOS 与电脑/安卓之间的全自动双向用户词库同步（通过元书 iCloud 同步目录 + macOS 桥接），请参考 [docs/userdb-sync.md](docs/userdb-sync.md)。

如果元书使用的是独立共享目录，需确保本仓库依赖的所有 schema、dict、lua、opencc 文件一并导入，不能只单独导入某一个方案文件。

部署脚本只覆盖 repo 里的配置文件，Rime 目录下的用户词库（`*.userdb`）、`user.yaml`、`installation.yaml`、`sync/` 不会被删除或覆盖；本机的 `private_phrase.txt` 存在时会一起同步，不存在时也不会删掉目标目录里已有的。

---

## 日常同步工作流

在任意平台修改配置后：

```bash
git add .
git commit -m "描述修改内容"
git push
```

其他平台同步：

```bash
git pull && python3 scripts/deploy.py    # macOS / Linux / Windows / WSL（或 ./scripts/deploy.sh）
```

iOS（元书）：运行 `python3 scripts/deploy-yuanshu.py <手机地址>`；Android（`ZrmTigerGo`）：更新 submodule 后发版构建 APK。

版本与更新日志使用全局安装的 `release-it`（配置见 `.release-it.json`，日志见 [CHANGELOG.md](CHANGELOG.md)）管理：

```bash
release-it --ci
```

### 个人短语（姓名 / 手机号 / 身份证）

自然码双拼里输入 `xm`（姓名）、`sf`（身份证号）、`sj`（手机号），这几个编码的第一候选会直接出对应信息，正常的双拼候选顺延到后面，仍可用数字键选择。抢票时不用逐个手打。

个人数据放在仓库根目录的 `info.json`（已加入 `.gitignore`，不会进公开仓库）：

```json
{
  "xm": "你的姓名",
  "sf": "你的身份证号",
  "sj": "你的手机号"
}
```

可以用 `python3 scripts/setup_private_phrase.py` 交互式生成或修改。`scripts/deploy-yuanshu.py` 部署时会自动把它转换成手机的 `RimeUserData/private_phrase.txt` 一起上传（每次部署都从 `info.json` 重新生成）；桌面端 `deploy.py` / `deploy.sh` 会同步仓库 `rime/` 下的 `private_phrase.txt`（没有 `info.json` 时也可直接手工维护该文件，每行 `编码<Tab>内容`）。

- 编码只能用英文字母，匹配不区分大小写；同一编码写多行会按顺序出多个候选。
- `xm` / `sf` / `sj` 本身也是自然码双拼音节（如 `xm` 是 xian、`sf` 是 sen、`sj` 是 san），个人候选固定排第一，正常双拼第一候选顺延为第二，仍可用数字键 `2` 选择。
- 改完重新部署；iOS 用 `deploy-yuanshu.py` 传完后在元书里点「重新部署」。

### 用户词库同步（各设备学到的词）

> 四平台完整同步指南（覆盖 macOS / Windows / Android `ZrmTigerGo` / iOS 元书双向闭环、FolderSync 与 iCloud 桥接脚本）：见 [docs/userdb-sync.md](docs/userdb-sync.md)。

git 只同步配置和词库文件。输入法根据选词学到的词和词频（`*.userdb`，本仓库中双拼与虎码反查共享 `rime_ice.userdb`）每台设备各一份，用 Rime 自带的「同步用户数据」合并，经由 Google Drive 的 `RimeSync` 文件夹中转（iOS 可经 macOS + iCloud 自动桥接）。用户词库带个人输入习惯，**不要放进本仓库**。

每台设备在 Rime 用户目录的 `installation.yaml` 里设置（这个文件不进仓库，部署脚本也不会覆盖）：

```yaml
installation_id: "macos"   # 每台设备取不同的名字，同步目录下会生成同名子文件夹
sync_dir: "<Google Drive 路径>/RimeSync"
```

| 平台 | `installation_id` | `sync_dir` / 同步方式 |
|------|------|------|
| macOS | `macos` | `/Users/<用户名>/Library/CloudStorage/GoogleDrive-<邮箱>/我的云端硬盘/RimeSync` |
| Windows | `windows` | `G:\\我的云端硬盘\\RimeSync`（盘符以 Google Drive 实际挂载的为准） |
| Android | `android` | `/sdcard/rime/sync`（由 FolderSync 与 Google Drive `RimeSync` 双向同步 `*.userdb.txt`） |
| iOS | `ios` | 元书指向 iCloud `RimeSync`，由 Mac `rsync` + `launchd` 定时桥接（或用 `scripts/deploy-yuanshu.py` 单向推送） |

改完后重新部署一次让设置生效。之后：

- `scripts/deploy.py` / `scripts/deploy.sh` 在 macOS 和 Windows 上部署后会自动同步一次（只在设置了 `sync_dir` 时）。
- 手动同步：鼠须管菜单栏 / 小狼毫托盘 → **同步用户数据**；macOS 命令行是 `"/Library/Input Methods/Squirrel.app/Contents/MacOS/Squirrel" --sync`。
- 每次同步会导出本机学到的词，并合并其他设备的词。在一台设备上用了一段时间后同步一次，再到另一台设备同步，两边就一致了。
- 同步时 Rime 也会把配置文件备份到自己的子文件夹，这是正常的；本机删掉的方案文件，备份里不会自动删除，可以手动清理。

---

## 词库

当前各层词库的条目数、体积、权重与各方案的接线关系，见 [docs/dict-inventory.md](docs/dict-inventory.md)；优化方案与实施结果见 [docs/dict-optimization-plan.md](docs/dict-optimization-plan.md)。

`ext`/`tencent` 的权重由 `scripts/reweight_tail.py` 按词长生成（3 字 9 / 4 字 5 / ≥5 字 1），≥9 字长词放在 `rime/optional/long-terms.dict.yaml` 且默认不挂载：需要时 `python3 scripts/deploy.py --long-terms`，移动端精简部署用 `--minimal`。改完词库跑 `python3 scripts/validate_dicts.py`。

## 目录结构

```
MyRimeConfig/
├── rime/                          # Rime 运行时配置（唯一同步源，部署后平铺到各平台 Rime 目录）
│   ├── cn_dicts/                  # 中文词典（精干底座 + auto/modern/brands/dev 自建词库）
│   ├── en_dicts/                  # 英文双层词典（melt_eng 热词补全 + en_full 全量精确匹配 + cn_en 混输）
│   ├── lua/                       # Lua 脚本（雾凇 + 虎码 + 连字符英文/双拼反查）
│   ├── opencc/                    # OpenCC 转换文件（含虎码拆分 hu_cf）
│   ├── default.yaml               # 全局配置（方案列表、快捷键等）
│   ├── rime.lua                   # 虎码 Lua 入口
│   ├── squirrel.yaml              # macOS 前端配置
│   ├── weasel.yaml                # Windows 前端配置
│   ├── yuanshu.yaml               # iOS 元书输入法前端配置
│   ├── myrime.trime.yaml          # Android ZrmTigerGo 主题（由 skins/build_trime.py 生成）
│   ├── tiger.schema.yaml          # 虎码单字方案
│   ├── double_pinyin.schema.yaml  # 自然码双拼方案
│   ├── double_pinyin_{trad,hk,tw}.schema.yaml  # 自然码双拼的繁体版
│   └── rime_ice.schema.yaml       # 雾凇全拼方案（同时作为自然码双拼与虎码反查的词库来源）
├── scripts/
│   ├── deploy.py                  # 全平台桌面端部署脚本（--long-terms 挂载长词库 / --minimal 跳过 optional/）
│   ├── deploy.sh                  # 部署脚本（macOS / Linux / Windows Git Bash）
│   ├── deploy-yuanshu.py          # 部署脚本（iOS 元书，经 WiFi 传输）
│   ├── setup_private_phrase.py    # 生成不入库的个人短语 rime/private_phrase.txt
│   ├── dictlib.py                 # 词库脚本共用工具（8105 字表、自然码编码、词典解析）
│   ├── dict_report.py             # 词库现状报告
│   ├── probe_rank.py              # 候选排序探针（改动前后 top-5 对比）
│   ├── reweight_tail.py           # 长尾词库按词长重权（9/5/1）
│   ├── split_long_terms.py        # 拆分 ≥9 字长词到 optional/
│   ├── gen_cn_en.py               # 生成中英混输词库编码
│   ├── user_vocab_candidates.py   # 用户词库回灌候选清单
│   └── validate_dicts.py          # 词库结构与不变量校验
├── skins/                         # 移动端皮肤共享规格与生成脚本（iOS 元书 build.py + Android build_trime.py）
└── docs/                          # 文档（词库现状 dict-inventory.md、优化路线 dict-optimization-plan.md、外部词库候选 dict-catalog.md、四平台词库同步方案 userdb-sync.md）
```

## 常用快捷键

| 按键 | 功能 |
|------|------|
| `F4` / `Ctrl+\`` / `Ctrl+F8` | 切换输入方案 |
| `` ` `` | 虎码中切换自然码双拼反查（移动端可长按逗号键） |
| `]` | 虎码中重复上屏上一个字（移动端可长按逗号键） |
| `-` / `=` | 候选翻页（`-` 仅在已翻页 `paging` 时上翻，避免拦截 `form-item` 等连字符英文） |
| `Shift` | 临时切换中/英文，上屏已输入内容 |
| `Caps Lock` | 清空输入并切换英文 |
