#!/usr/bin/env python3
"""将本仓库的 rime/ 配置部署到桌面端 Rime 配置目录。

用法:
    python3 scripts/deploy.py [macos|linux-ibus|linux-fcitx5|windows] [--dry-run] [--no-reload] [--no-sync]

支持 macOS（鼠须管）、Linux（fcitx5-rime / ibus-rime）、Windows（小狼毫，原生终端与 WSL 均可）。
仅使用 Python 标准库，不依赖 bash 或 rsync。
"""

import argparse
import filecmp
import fnmatch
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
RIME_SRC = REPO_DIR / "rime"

PLATFORMS = ("macos", "linux-ibus", "linux-fcitx5", "windows")
SQUIRREL_BIN = Path("/Library/Input Methods/Squirrel.app/Contents/MacOS/Squirrel")

PROTECTED_DIRS = ("build", "sync")
PROTECTED_DIR_PATTERNS = ("*.userdb",)
EXCLUDED_FILES = ("user.yaml", "installation.yaml", "weasel.custom.yaml")
EXCLUDED_FILE_PATTERNS = ("*.userdb.txt", "*.trime.yaml")
# 本机个人文件：存在就同步，仓库里没有时也不删除目标目录里的
LOCAL_ONLY_FILE_PATTERNS = ("private_phrase*.txt",)


def is_wsl():
    return sys.platform.startswith("linux") and "microsoft" in platform.uname().release.lower()


def _pgrep_exact(name):
    if not shutil.which("pgrep"):
        return False
    res = subprocess.run(["pgrep", "-x", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return res.returncode == 0


def detect_platform():
    """自动识别当前运行平台。"""
    if sys.platform == "darwin":
        return "macos"
    if sys.platform in ("win32", "cygwin", "msys"):
        return "windows"
    if sys.platform.startswith("linux"):
        if _pgrep_exact("fcitx5"):
            return "linux-fcitx5"
        if _pgrep_exact("ibus-daemon") or (Path.home() / ".config" / "ibus" / "rime").is_dir():
            return "linux-ibus"
        if is_wsl() and not (Path.home() / ".local" / "share" / "fcitx5" / "rime").is_dir():
            return "windows"
        return "linux-fcitx5"
    return "unknown"


def _win_appdata_from_wsl():
    try:
        out = subprocess.check_output(
            ["cmd.exe", "/c", "echo %APPDATA%"],
            stderr=subprocess.DEVNULL,
            cwd="/mnt/c",
        )
        win_path = out.decode("utf-8", "replace").strip()
        if not win_path or win_path == "%APPDATA%":
            return None
        return subprocess.check_output(["wslpath", "-u", win_path]).decode("utf-8").strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def resolve_rime_dir(plat):
    """根据平台返回目标 Rime 配置目录。"""
    home = Path.home()
    if plat == "macos":
        return home / "Library" / "Rime"
    if plat == "linux-ibus":
        return home / ".config" / "ibus" / "rime"
    if plat == "linux-fcitx5":
        return home / ".local" / "share" / "fcitx5" / "rime"
    if plat == "windows":
        if sys.platform == "win32":
            appdata = os.environ.get("APPDATA")
            if appdata:
                return Path(appdata) / "Rime"
        elif is_wsl():
            appdata = _win_appdata_from_wsl()
            if appdata:
                return Path(appdata) / "Rime"
        else:
            appdata = os.environ.get("APPDATA")
            if appdata:
                if shutil.which("cygpath"):
                    unix_path = subprocess.check_output(["cygpath", "-u", appdata]).decode("utf-8").strip()
                    return Path(unix_path) / "Rime"
                return Path(appdata) / "Rime"
        sys.exit("!!! 无法获取 Windows APPDATA 路径，请在 Windows 原生终端或配置了 cmd.exe 的 WSL 中运行")
    sys.exit(f"!!! 未知平台: {plat}\n用法: {sys.argv[0]} [{'|'.join(PLATFORMS)}]")


def _matches_any(name, exacts, patterns):
    return name in exacts or any(fnmatch.fnmatch(name, pat) for pat in patterns)


def is_protected_dir(name):
    return _matches_any(name, PROTECTED_DIRS, PROTECTED_DIR_PATTERNS)


def is_excluded_file(name):
    return _matches_any(name, EXCLUDED_FILES, EXCLUDED_FILE_PATTERNS)


def is_local_only_file(name):
    return any(fnmatch.fnmatch(name, pat) for pat in LOCAL_ONLY_FILE_PATTERNS)


def _same_file(src_path, dst_path):
    st_src = src_path.stat()
    st_dst = dst_path.stat()
    if st_src.st_size != st_dst.st_size:
        return False
    if st_src.st_mtime_ns == st_dst.st_mtime_ns:
        return True
    return filecmp.cmp(src_path, dst_path, shallow=False)


def _is_excluded_rel(rel, excludes):
    return any(fnmatch.fnmatch(rel.as_posix(), pat) for pat in excludes)


def _collect_source(src_dir, excludes=()):
    src_files = {}
    src_dirs = set()
    for root, dirnames, filenames in os.walk(src_dir):
        dirnames[:] = sorted(d for d in dirnames if not is_protected_dir(d))
        rel_root = Path(root).relative_to(src_dir)
        dirnames[:] = [d for d in dirnames if not _is_excluded_rel(rel_root / d, excludes)]
        if rel_root != Path("."):
            src_dirs.add(rel_root)
        for name in sorted(filenames):
            if name == ".DS_Store" or is_excluded_file(name):
                continue
            rel_file = rel_root / name if rel_root != Path(".") else Path(name)
            src_files[rel_file] = Path(root) / name
    return src_files, src_dirs


def _apply_copy(src_path, dst_path):
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    if dst_path.is_dir() and not dst_path.is_symlink():
        shutil.rmtree(dst_path)
    elif dst_path.is_symlink():
        dst_path.unlink()
    shutil.copy2(src_path, dst_path)


def sync_files(src_dir, dst_dir, dry_run=False, excludes=()):
    """将 src_dir 同步到 dst_dir，排除并保留用户数据及平台特有文件。"""
    src_files, src_dirs = _collect_source(src_dir, excludes)
    added = []
    updated = []
    unchanged = 0
    deleted = []

    if not dry_run:
        dst_dir.mkdir(parents=True, exist_ok=True)

    dst_exists = dst_dir.is_dir()
    for rel, src_path in sorted(src_files.items()):
        dst_path = dst_dir / rel
        if not dst_exists or (not dst_path.exists() and not dst_path.is_symlink()):
            added.append(rel)
            if not dry_run:
                _apply_copy(src_path, dst_path)
        elif dst_path.is_symlink() or dst_path.is_dir() or not _same_file(src_path, dst_path):
            updated.append(rel)
            if not dry_run:
                _apply_copy(src_path, dst_path)
        else:
            unchanged += 1

    if dst_exists:
        visited_dirs = []
        for root, dirnames, filenames in os.walk(dst_dir, topdown=True):
            dirnames[:] = sorted(d for d in dirnames if not is_protected_dir(d))
            rel_root = Path(root).relative_to(dst_dir)
            dirnames[:] = [d for d in dirnames if not _is_excluded_rel(rel_root / d, excludes)]
            if rel_root != Path("."):
                visited_dirs.append((rel_root, Path(root)))
            for name in sorted(filenames):
                if name == ".DS_Store" or is_excluded_file(name):
                    continue
                rel_file = rel_root / name if rel_root != Path(".") else Path(name)
                if rel_file not in src_files:
                    if is_local_only_file(name):
                        continue
                    deleted.append(rel_file)
                    if not dry_run:
                        (Path(root) / name).unlink()

        if not dry_run:
            for rel_dir, abs_dir in reversed(visited_dirs):
                if rel_dir not in src_dirs:
                    try:
                        if not any(abs_dir.iterdir()):
                            abs_dir.rmdir()
                    except OSError:
                        pass

    prefix = "[dry-run] " if dry_run else ""
    for rel in added:
        print(f"    {prefix}+ {rel.as_posix()}")
    for rel in updated:
        print(f"    {prefix}~ {rel.as_posix()}")
    for rel in deleted:
        print(f"    {prefix}- {rel.as_posix()}")
    print(f">>> {prefix}同步统计: 新增 {len(added)}，更新 {len(updated)}，删除 {len(deleted)}，未变 {unchanged}")


LONG_TERMS_LINE = "  - optional/long-terms"


def set_long_terms(rime_dir, enabled):
    """在部署目录的 rime_ice.dict.yaml 里挂载/取消挂载可选长词库。"""
    path = rime_dir / "rime_ice.dict.yaml"
    if not path.is_file():
        print(">>> 未找到 rime_ice.dict.yaml，跳过长词库挂载")
        return
    text = path.read_text(encoding="utf-8")
    mounted = "\n" + LONG_TERMS_LINE
    commented = "\n  # " + LONG_TERMS_LINE.strip()
    if enabled:
        if mounted in text:
            print(">>> 长词库已挂载")
            return
        if commented in text:
            path.write_text(text.replace(commented, mounted, 1), encoding="utf-8")
            print(">>> 已挂载 optional/long-terms")
        else:
            print(">>> !!! rime_ice.dict.yaml 里找不到 `# - optional/long-terms`，请手动挂载")
    else:
        if commented in text:
            print(">>> 长词库未挂载")
            return
        if mounted in text:
            path.write_text(text.replace(mounted, commented, 1), encoding="utf-8")
            print(">>> 已取消挂载 optional/long-terms")


def has_sync_dir(rime_dir):
    inst = rime_dir / "installation.yaml"
    if not inst.is_file():
        return False
    text = inst.read_text(encoding="utf-8", errors="replace")
    return bool(re.search(r"^sync_dir:\s*\S+", text, re.M))


def _find_weasel_deployer():
    reg_keys = (r"SOFTWARE\WOW6432Node\Rime\Weasel", r"SOFTWARE\Rime\Weasel")
    if sys.platform == "win32":
        import winreg

        for key_path in reg_keys:
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
                    root, _ = winreg.QueryValueEx(key, "WeaselRoot")
                    if root:
                        deployer = Path(root) / "WeaselDeployer.exe"
                        if deployer.is_file():
                            return deployer
            except OSError:
                continue
        return None

    if is_wsl():
        for key_path in reg_keys:
            res = subprocess.run(
                ["reg.exe", "query", f"HKLM\\{key_path}", "/v", "WeaselRoot"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                cwd="/mnt/c",
            )
            if res.returncode != 0:
                continue
            out = res.stdout.decode("utf-8", "replace")
            m = re.search(r"REG_SZ\s+(.+)", out)
            if m:
                win_root = m.group(1).strip()
                unix_root = subprocess.check_output(["wslpath", "-u", win_root]).decode("utf-8").strip()
                deployer = Path(unix_root) / "WeaselDeployer.exe"
                if deployer.is_file():
                    return deployer
    return None


def trigger_deploy(plat, rime_dir, no_sync=False):
    """触发对应平台输入法重新部署，并在配置了 sync_dir 时同步用户词库。"""
    if plat == "macos":
        if SQUIRREL_BIN.is_file() and os.access(SQUIRREL_BIN, os.X_OK):
            print(">>> 触发重新部署...")
            subprocess.check_call([str(SQUIRREL_BIN), "--reload"])
            if not no_sync and has_sync_dir(rime_dir):
                print(">>> 同步用户词库...")
                subprocess.check_call([str(SQUIRREL_BIN), "--sync"])
        else:
            print(">>> 未找到鼠须管，请手动点击「重新部署」")
        return

    if plat == "linux-ibus":
        if shutil.which("ibus"):
            print(">>> 重启 ibus（ibus-rime 启动时会重新部署有变动的文件）...")
            subprocess.check_call(["ibus", "restart"])
        else:
            print(">>> 未找到 ibus，请手动重新部署")
        return

    if plat == "linux-fcitx5":
        if shutil.which("fcitx5-remote"):
            print(">>> 重新加载 fcitx5...")
            subprocess.check_call(["fcitx5-remote", "-r"])
        else:
            print(">>> 未找到 fcitx5-remote，请手动重新部署")
        return

    if plat == "windows":
        deployer = _find_weasel_deployer()
        if deployer:
            print(">>> 触发重新部署...")
            subprocess.check_call([str(deployer), "/deploy"])
            if not no_sync and has_sync_dir(rime_dir):
                print(">>> 同步用户词库...")
                subprocess.check_call([str(deployer), "/sync"])
        else:
            print(">>> 未找到小狼毫，请在系统托盘右键小狼毫图标，点击「重新部署」")


def main():
    parser = argparse.ArgumentParser(
        description="将本仓库 rime/ 配置部署到当前桌面平台的 Rime 配置目录"
    )
    parser.add_argument(
        "platform",
        nargs="?",
        choices=PLATFORMS,
        help="目标平台（省略时自动检测）",
    )
    parser.add_argument("--dry-run", action="store_true", help="仅预览文件变更，不写入也不触发部署")
    parser.add_argument("--no-reload", action="store_true", help="仅同步文件，不触发重新部署与词库同步")
    parser.add_argument("--long-terms", action="store_true", help="在目标目录挂载可选长词库 optional/long-terms")
    parser.add_argument("--minimal", action="store_true", help="不部署 optional/ 目录（长词库等可选词库）")
    parser.add_argument("--no-sync", action="store_true", help="重新部署后跳过用户词库同步")
    args = parser.parse_args()

    if not RIME_SRC.is_dir():
        sys.exit(f"!!! 找不到 Rime 配置目录: {RIME_SRC}")

    plat = args.platform or detect_platform()
    if plat not in PLATFORMS:
        sys.exit(f"!!! 无法识别平台: {plat}，请手动指定: {', '.join(PLATFORMS)}")

    rime_dir = resolve_rime_dir(plat)
    print(f">>> 部署平台: {plat}")
    print(f">>> 目标目录: {rime_dir}")

    excludes = ("optional", "optional/*") if args.minimal else ()
    sync_files(RIME_SRC, rime_dir, dry_run=args.dry_run, excludes=excludes)
    if args.dry_run:
        print(">>> [dry-run] 完成（未修改任何文件，也未触发重新部署）")
        return

    print(">>> 文件同步完成")
    set_long_terms(rime_dir, enabled=args.long_terms and not args.minimal)
    if not args.no_reload:
        trigger_deploy(plat, rime_dir, no_sync=args.no_sync)
    print(">>> 完成！")


if __name__ == "__main__":
    main()
