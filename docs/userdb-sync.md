# 四平台用户词库同步方案（macOS / Windows / Android / iOS）

本仓库通过 Git 同步配置文件与静态词库，而各设备在日常打字中动态学习到的新词和词频（用户词典 `*.userdb`）**不进 Git 仓库**，应使用 Rime 原生的 `sync`（用户数据同步）机制在多端之间导出快照并交叉合并。

---

## 一、总览与核心原理

### 1.1 两类词库各走各的路

| 词库类型 | 本仓库对应内容 | 同步方式 | 说明 |
|---|---|---|---|
| **静态配置 / 固定短语** | `rime/` 下的 `default.yaml`、各 `*.schema.yaml`、`cn_dicts/`、`en_dicts/`、`custom_phrase_double.txt` 等 | **Git 仓库 + 部署脚本**（以及 Android `ZrmTigerGo` 发版 APK） | 只读配置，统一版本管理 |
| **动态用户词库** | `rime_ice.userdb/`（选词记录、自造词、动态调频） | **Rime 原生 `sync_dir` 机制**（导出 `*.userdb.txt` 文本快照交叉合并） | 每台设备独立产生，双向融合 |

> **本仓库启用了动态用户词库的方案**：
> - **自然码双拼**（`double_pinyin.schema.yaml`）：主翻译器默认开启用户词典（`dictionary: rime_ice`），记录到 `rime_ice.userdb`。
> - **虎码单字**（`tiger.schema.yaml`）：主表设置了 `enable_user_dict: false`（纯单字、不调频、不产生动态词库）；但 `` ` `` 键进入的**双拼反查**（`reverse_lookup`）设了 `dictionary: rime_ice` 与 `enable_user_dict: true`，与自然码双拼**共享同一个 `rime_ice.userdb`**。
>
> 也就是说，四端真正需要互相同步的动态词库核心就是 **`rime_ice.userdb`**。

### 1.2 为什么能安全多端合并？（绝对不能直接同步 `*.userdb/`）

Rime 引擎自带了天然防冲突的分布式同步设计：

1. 每台设备在 `installation.yaml` 中设置**互不相同**的 `installation_id`（例如 `macos`、`windows`、`android`、`ios`），并指向同一个（或保持双向镜向同步的）`sync_dir`。
2. 执行「同步用户数据」时，Rime 会做两件事：
   - **导出**：将本机本地的二进制数据库 `rime_ice.userdb/` 导出为文本快照，写入 `<sync_dir>/<本机 installation_id>/rime_ice.userdb.txt`（只写自己的子目录，不会写别的设备目录）。
   - **合并**：扫描 `<sync_dir>/` 下**所有其他设备的子目录**，读取它们导出的 `*.userdb.txt`，按时间戳与词频合并进本机的 `rime_ice.userdb/`。

⚠️ **核心铁律：绝对不要用网盘直接同步 Rime 用户目录下的 `*.userdb/` 文件夹（LevelDB/二进制文件）。** 多端并发读写二进制索引极易导致数据库损坏、锁死或词频错乱；**只能同步 `sync_dir` 中的文本快照**。

---

## 二、四平台方案对比与选型

结合你当前的环境（已在使用 **Google Drive `RimeSync`** 管理 macOS / Windows，Android 使用 **ZrmTigerGo**，iOS 使用 **元书输入法**），给出以下三种方案：

| 方案 | 同步拓扑 | 自动化与双向性 | 所需工具 | 优缺点 |
|---|---|---|---|---|
| **方案 A（推荐主方案）：Google Drive + Mac iCloud 桥接** | macOS / Windows / Android 共用 Google Drive `RimeSync/`；iOS 元书用 iCloud Drive，由 macOS 自动桥接 | **全自动真双向闭环**（Android 与 Mac/Win 全自动，iOS 经 Mac 秒级/定时中转） | Google Drive 桌面端（已有）、Android 端 FolderSync（或 Autosync）、macOS 自带 `rsync` + `launchd` | 零额外费用，沿用现有 Google Drive 架构，不用在 iOS 折腾第三方 WebDAV/Syncthing 客户端 |
| **方案 A2（轻量折中）：Google Drive + WiFi 局域网按需同步** | macOS / Windows / Android 同上；iOS 通过本仓库 `scripts/deploy-yuanshu.py` 传输快照 | **Mac/Win/Android 双向，iOS 默认单向推送**（需反向时可从元书导出） | 无需在手机安装同步插件 | 最简单、零后台进程，适合几乎只在手机上打字、很少需要把 iOS 新词回流到电脑的场景 |
| **方案 B（去商业网盘 / 局域网 P2P）：Syncthing** | macOS / Windows / Android 直连 Syncthing；iOS 用 Möbius Sync 或仍经 Mac iCloud 桥接 | 四端双向实时/定时 | 各端安装 Syncthing | 不依赖 Google Drive 梯子/网络环境，但国内外网络配置及 iOS 付费软件略繁琐 |
| **方案 C（WebDAV）：坚果云 / 自建 AList** | macOS / Windows（Rclone / 同步盘）+ Android（FolderSync）+ iOS 元书内置网络存储 | **Mac/Win/Android 自动双向；iOS 手动点击上传/下载** | WebDAV 服务（坚果云 / AList） | 元书 v1.10+ 原生支持 WebDAV，但官方提示网盘主要适合文件上传/下载，**无法自动定时合并**，不如方案 A 省心 |

> **结论建议**：优先采用 **方案 A（Google Drive 统一中枢 + macOS iCloud 桥接）**。四台设备里只有 iOS 元书处于沙盒内且原生亲和 iCloud，而你正好有 macOS，在 Mac 上用系统自带的 `rsync` + `launchd` 在后台把 iCloud 与 Google Drive 的 `RimeSync` 对齐，就能零成本打通全平台真双向闭环。

---

## 三、手把手配置步骤（方案 A）

先约定四台设备的唯一 `installation_id`（建议全小写、无空格）：

| 平台 | 输入法前端 | `installation_id` | 用户配置目录 | 本地 `sync_dir` |
|---|---|---|---|---|
| macOS | 鼠须管（Squirrel） | `macos` | `~/Library/Rime/` | Google Drive 挂载目录下的 `RimeSync` |
| Windows | 小狼毫（Weasel） | `windows` | `%APPDATA%\Rime\` | Google Drive 挂载盘下的 `RimeSync` |
| Android | ZrmTigerGo（Trime） | `android` | `/sdcard/rime/` | `/sdcard/rime/sync`（由 FolderSync 与 Google Drive 双向同步） |
| iOS | 元书输入法（Yuanshu） | `ios` | App 内置 `RimeUserData/` | iCloud Drive 下的 `RimeSync`（由 Mac 与 Google Drive 双向桥接） |

---

### 3.1 macOS（鼠须管 Squirrel）

1. 打开 `~/Library/Rime/installation.yaml`（注意：此文件不进 Git，部署脚本不会覆盖），确认包含以下两行：

   ```yaml
   installation_id: "macos"
   sync_dir: "/Users/<你的用户名>/Library/CloudStorage/GoogleDrive-<你的邮箱>/我的云端硬盘/RimeSync"
   ```

2. 确保 Google Drive 客户端将该 `RimeSync` 目录设为 **「离线可用 / Make available offline」**（防止文件停留在云端占位状态导致 Rime 读不到快照）。
3. 触发同步：
   - 平时跑 `./scripts/deploy.sh`，部署完成后会自动执行 `"$SQUIRREL" --sync`。
   - 日常仅同步词库可执行：
     ```bash
     "/Library/Input Methods/Squirrel.app/Contents/MacOS/Squirrel" --sync
     ```
     或在菜单栏鼠须管图标点击 **「同步用户数据」**。

---

### 3.2 Windows（小狼毫 Weasel）

1. 打开 `%APPDATA%\Rime\installation.yaml`，确认内容（YAML 双引号中反斜杠需写为 `\\`，或改用单引号 `'G:\...\RimeSync'`）：

   ```yaml
   installation_id: "windows"
   sync_dir: "G:\\我的云端硬盘\\RimeSync"
   ```
   *(盘符 `G:` 以你本机 Google Drive 实际挂载盘符为准。)*

2. 同理，在 Google Drive 桌面端右键 `RimeSync` 文件夹 → **离线访问 → 离线可用**。
3. 触发同步：
   - Git Bash 运行 `./scripts/deploy.sh` 会在部署后自动调用 `WeaselDeployer.exe /sync`。
   - 手动同步可右键系统托盘小狼毫图标 → **同步用户数据**，或执行：
     ```powershell
     & "C:\Program Files\Rime\weasel-0.17.4\WeaselDeployer.exe" /sync
     ```
     *(实际安装路径以你电脑上的小狼毫版本号目录为准。)*

---

### 3.3 Android（ZrmTigerGo）

Android 的本地用户目录位于 `/sdcard/rime/`。由于 Android 无法像桌面端那样直接挂载 Google Drive 盘符，采用 **「Rime 同步到本地 `/sdcard/rime/sync` + 同步软件接力到 Google Drive `RimeSync`」**：

1. **配置 `installation.yaml`**：
   在手机 `/sdcard/rime/installation.yaml` 中编辑或新建（注意：首次部署之后 ZrmTigerGo 会生成基础文件，如已有 `installation_id` 则直接修改即可）：

   ```yaml
   installation_id: "android"
   sync_dir: "/sdcard/rime/sync"
   ```

2. **开启定时同步或手动同步**：
   - 在 **ZrmTigerGo → 方案设置（或个人设置）** 中找到 **「立即同步用户数据」** 测试一次，确认手机上生成了 `/sdcard/rime/sync/android/rime_ice.userdb.txt`。
   - 可同时在设置中开启 **「后台定时同步」**，让系统定期触发本地导出与合并（`BackgroundSyncWork` 会在后台调用 `syncUserData()`）。

3. **配置 Google Drive ↔ 手机文件夹双向同步**：
   在手机安装 **FolderSync**（或 **Autosync for Google Drive / DriveSync**），新增一条同步对：
   - **远端账户**：你的 Google Drive
   - **远端文件夹**：`/我的云端硬盘/RimeSync`
   - **本地文件夹**：`/sdcard/rime/sync`
   - **同步类型**：**双向（Two-way）**
   - **过滤规则（强烈建议）**：只同步 **`*.userdb.txt`**（排除 `*.yaml`、`*.schema.yaml`、`*.dict.yaml` 等）。
     - 原因：Rime 每次执行同步都会顺便把本地配置备份一份到 `<id>/` 下；如果 Android 把桌面端备份的 `.yaml` 过滤掉不拉取，可以大幅减少无线流量消耗和无关冲突，只保留干净的词库文本快照。
   - **冲突解决**：保留较新文件（由于每个设备只写自己的 `<installation_id>/` 子目录，**正常情况下永远不会有同名文件冲突**）。
   - **定时计划**：例如每 1～2 小时自动同步一次（或充电/连 WiFi 时触发）。

---

### 3.4 iOS（元书输入法 Yuanshu）

提供 **A1（推荐：iCloud + Mac 定时桥接全双向）** 和 **A2（纯 WiFi 局域网脚本按需推送）** 两种方式，二选一即可，不要混用同步目录以免混淆。

#### 方式 A1：iCloud + macOS 自动桥接（四端真双向）

**第 1 步：在元书 App 中设置同步路径**

1. 打开手机 **元书输入法 → 「RIME」页面 → 「同步文件路径设置」**。
2. 选择 **iCloud Drive** 下的专用同步目录，例如在 iCloud Drive 根目录创建并选择 `RimeSync`（即 Mac 上的 `~/Library/Mobile Documents/com~apple~CloudDocs/RimeSync`）。
3. 将元书中的 **同步文件夹名称**（对应 `installation_id`）设为 `ios`（确保与 `macos` / `windows` / `android` 不重名）。
4. 在元书点一次 **「同步」**，确认 iCloud Drive 的 `RimeSync/ios/` 下出现 `rime_ice.userdb.txt`。

**第 2 步：在 macOS 上建立 iCloud ↔ Google Drive 双向桥接**

Mac 同时原生挂载着 iCloud Drive 和 Google Drive，只需要一条 `rsync -ru`（只更新比目标端新的文件、不删除）即可在后台安全完成双向同步。

创建脚本 `~/.local/bin/rime-sync-bridge.sh`（记得赋予执行权限 `chmod +x ~/.local/bin/rime-sync-bridge.sh`）：

```bash
#!/usr/bin/env bash
set -euo pipefail

GDRIVE_SYNC="$HOME/Library/CloudStorage/GoogleDrive-<你的邮箱>/我的云端硬盘/RimeSync"
ICLOUD_SYNC="$HOME/Library/Mobile Documents/com~apple~CloudDocs/RimeSync"

[ -d "$GDRIVE_SYNC" ] || { echo "Google Drive RimeSync 不存在: $GDRIVE_SYNC" >&2; exit 0; }
[ -d "$ICLOUD_SYNC" ] || { echo "iCloud RimeSync 不存在: $ICLOUD_SYNC" >&2; exit 0; }

# 仅双向同步 *.userdb.txt（各设备只写自己目录，-u 按较新 mtime 覆盖，不传播备份的 .yaml）
OPTS=( -rtu --prune-empty-dirs --include='*/' --include='*.userdb.txt' --exclude='*' )

# 1. Google Drive (macos / windows / android) -> iCloud
rsync "${OPTS[@]}" "$GDRIVE_SYNC/" "$ICLOUD_SYNC/"

# 2. iCloud (ios) -> Google Drive
rsync "${OPTS[@]}" "$ICLOUD_SYNC/" "$GDRIVE_SYNC/"
```

**第 3 步：配置 macOS `launchd` 定时任务（后台自动运行）**

新建 `~/Library/LaunchAgents/com.myrime.sync-bridge.plist`（将 `<你的用户名>` 替换为实际用户名）：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.myrime.sync-bridge</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/<你的用户名>/.local/bin/rime-sync-bridge.sh</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>StartInterval</key>
  <integer>600</integer>
  <key>StandardOutPath</key>
  <string>/tmp/rime-sync-bridge.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/rime-sync-bridge.log</string>
</dict>
</plist>
```

加载定时任务（每 10 分钟及开机登录时自动同步一次）：

```bash
launchctl load -w ~/Library/LaunchAgents/com.myrime.sync-bridge.plist
# 立即手动测试运行一次：
launchctl start com.myrime.sync-bridge
```

> **提示**：如果你还希望 Mac 每次自动同步完云端快照后也顺便合并进本机鼠须管，可以在 `rime-sync-bridge.sh` 末尾追加一行：
> `"/Library/Input Methods/Squirrel.app/Contents/MacOS/Squirrel" --sync || true`

---

#### 方式 A2：使用 `scripts/deploy-yuanshu.py`（无需 Mac 常驻桥接，按需单向推送）

如果你暂时不想开 iCloud 桥接，且日常主要是电脑向手机同步词库，可以直接用仓库自带的 WiFi 传输脚本：

1. 在元书内打开 **WiFi 传输**，手机与电脑在同一局域网。
2. 电脑上先同步一次本地用户数据（让 `RimeSync/` 拥有最新的 `macos/`、`windows/`、`android/` 快照），然后运行：
   ```bash
   python3 scripts/deploy-yuanshu.py 192.168.x.x
   ```
   脚本会自动读取本机 `installation.yaml` 中的 `sync_dir`（在 WSL 下若路径为 Windows 盘符会自动调用 PowerShell 读取），将其他设备的 `*.userdb.txt` 传到手机 `RimeUserData/sync/<设备名>/` 中。
3. 传完后在元书内点击 **「重新部署」→「同步」** 即可合并电脑与安卓学到的词。
4. 若偶尔想把元书里新造的词回流给其他设备，只需在元书开启 WiFi 传输后在浏览器访问该地址，进入 `RimeUserData/sync/<元书设备名>/` 把 `rime_ice.userdb.txt` 下载放到电脑 `RimeSync/ios/` 目录下即可。

---

## 四、日常工作流与验证方法

### 4.1 验证四端是否真正打通

用一条**现实中词库不存在的测试自造词**（例如用双拼打出「测试词库连通」或某个生僻组合并依次选字上屏让 Rime 记住）逐端验证：

1. **检查快照文件生成**：
   在 Google Drive `RimeSync/` 目录中确认已存在四个独立子目录，且里面都有近期更新的文本快照：
   - `RimeSync/macos/rime_ice.userdb.txt`
   - `RimeSync/windows/rime_ice.userdb.txt`
   - `RimeSync/android/rime_ice.userdb.txt`
   - `RimeSync/ios/rime_ice.userdb.txt`
   可以用 grep 直接检查快照文本里是否出现了刚才造的词条：
   ```bash
   grep "测试词库连通" ~/Library/CloudStorage/GoogleDrive-*/我的云端硬盘/RimeSync/*/rime_ice.userdb.txt
   ```
2. **跨端打出验证**：
   - 在 **Windows** 用自然码双拼制造一个新词组并上屏 → 点击「同步用户数据」→ 等待网盘上传。
   - 在 **macOS / Android / iOS** 等云盘/FolderSync/iCloud 同步完文件后，各端点击一次「同步用户数据」（或 iOS 元书「同步」）。
   - 在另外三端输入同一组双拼编码，如果该词组已经出现在首选/前排，说明全链路闭环已完全打通。

---

## 五、常见避坑指南

1. **云盘「按需加载 / 在线占位」坑**：
   Google Drive 桌面版和 macOS iCloud Drive 默认开启按需下载，没点开过的文件本地可能只有占位符，`rime_sync` 或 `rsync` 会读取失败或超时。务必把 `RimeSync` 文件夹设为**始终离线保留（Keep Downloaded / Make Available Offline）**。
2. **`installation_id` 重复导致快照互相覆盖**：
   四台设备必须用不同的 `installation_id`。如果重装系统或换新手机后恢复备份，记得检查 `installation.yaml` 里的 `installation_id` 是否和现有设备冲突；同台设备重装后保留旧 ID 或更换新 ID 均可，更换新 ID 时旧目录快照仍可保留在 `RimeSync/` 中供继续合并。
3. **元书三个同步入口不要混用**：
   - **RIME 同步（同步文件路径设置）**：合并 `*.userdb.txt` 自造词（本方案核心）。
   - **iCloud 方案复制**：用于在「更新方案/配置文件」时把整套 yaml 覆盖到手机（若平时改配置用 `scripts/deploy-yuanshu.py`，建议关闭「部署前自动从 iCloud 复制」，防止旧配置盖掉 WiFi 刚传的新配置）。
   - **网络存储（WebDAV）**：手动备份与上传/下载整个目录，和 RIME 自造词合并不是同一回事。
4. **Google Drive / iCloud 里的 `.yaml` 备份文件属于正常现象**：
   Rime 每次执行 `sync` 都会顺便把本地生效的 `.yaml` 配置文件抄一份到 `<sync_dir>/<id>/` 做备份（不会影响别的设备）。建议 Android FolderSync 和 Mac `rsync` 桥接只同步 `*.userdb.txt`，能避免无效大文件来回传输。
5. **Android 部署覆盖问题**：
   `/sdcard/rime/` 下不要手动残留与 `MyRimeConfig` 同名的 `.yaml`（如 `default.yaml`、`tiger.schema.yaml`），否则会覆盖 `ZrmTigerGo` 内置的最新方案；只保留 `installation.yaml`、`user.yaml`、`*.userdb/` 和 `sync/` 即可。
