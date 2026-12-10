"""自動更新（手機，和沒有用 git 的電腦）：從 GitHub 的 main 抓新版（main 上只有你用 收更新.bat 發佈過、測試全過的版本）。

- 有網路時每天最多檢查一次（設定 auto_update），有新版就換掉 Magpie/app 裡的程式；設定和下載的檔案不會動。
- 換到一半失敗會恢復成舊版。
- 開發資料夾（有 .git）不會自我更新：那邊用 git / 收更新.bat。
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

from . import REPO, __version__, jsonfile, paths

ZIP_URL = f"https://github.com/{REPO}/archive/refs/heads/main.zip"
RELEASE_URL = f"https://raw.githubusercontent.com/{REPO}/main/release.json"
STATE_FILE = "update_state.json"
CHECK_EVERY = 24 * 3600
ENGINE_PACKAGES = ("yt-dlp", "gallery-dl")


def parse_version(v):
    nums = [int(x) for x in re.findall(r"\d+", str(v))[:3]]
    return tuple(nums + [0] * (3 - len(nums)))


def _fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": f"Magpie/{__version__}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def latest_release(fetch=_fetch):
    """main 上的 release.json（版本、更新說明）。"""
    return json.loads(fetch(RELEASE_URL).decode("utf-8"))


def app_root():
    """目前執行中的程式所在的資料夾（run.py 那一層）。"""
    return Path(__file__).resolve().parent.parent


def is_dev_checkout(root=None):
    return (Path(root or app_root()) / ".git").exists()


def version_in(folder):
    init = Path(folder) / "magpie" / "__init__.py"
    m = re.search(r'__version__\s*=\s*"([^"]+)"', init.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def install_zip(data, target, inplace=None):
    """把 GitHub 的 zip（Magpie-main/…）裝到 target。先解到旁邊的暫存資料夾、檢查過再換；失敗恢復舊版。回傳新版本號。"""
    target = Path(target)
    staging = target.with_name(target.name + ".new")
    backup = target.with_name(target.name + ".old")
    for p in (staging, backup):
        shutil.rmtree(p, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        top = names[0].split("/")[0] + "/" if names else ""
        staging.mkdir(parents=True)
        for name in names:
            if not name.startswith(top) or name.endswith("/"):
                continue
            rel = name[len(top):]
            if not rel or ".." in Path(rel).parts:
                continue
            dest = staging / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(name) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
    if not (staging / "run.py").is_file() or not (staging / "magpie" / "__init__.py").is_file():
        shutil.rmtree(staging, ignore_errors=True)
        raise RuntimeError("下載的檔案不完整（找不到 run.py）")
    new_version = version_in(staging)
    if inplace is None:
        inplace = sys.platform.startswith("win")
    if inplace:
        # Windows：Magpie 正在跑時，它的資料夾不能改名（「資料夾使用中」），改成直接把新檔案蓋上去
        try:
            shutil.copytree(str(staging), str(target), dirs_exist_ok=True)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        return new_version
    try:
        if target.exists():
            target.rename(backup)
        staging.rename(target)
    except OSError:
        if backup.exists() and not target.exists():
            backup.rename(target)
        shutil.rmtree(staging, ignore_errors=True)
        raise
    shutil.rmtree(backup, ignore_errors=True)
    return new_version


def update_app(log=print, fetch=_fetch, root=None, force=False):
    """檢查並更新程式本身。回傳 (有沒有更新, 訊息)。"""
    root = Path(root or app_root())
    if is_dev_checkout(root):
        return False, "這是開發資料夾（有 .git），不自我更新：請用 git 或 收更新.bat"
    try:
        rel = latest_release(fetch)
    except Exception as e:
        return False, f"讀不到 GitHub 上的版本（{e}）"
    latest = str(rel.get("version", "0"))
    if not force and parse_version(latest) <= parse_version(__version__):
        return False, f"已經是最新版 v{__version__}"
    log(f"有新版 v{latest}（目前 v{__version__}），下載中…")
    try:
        new_version = install_zip(fetch(ZIP_URL, timeout=120), root)
    except Exception as e:
        return False, f"更新失敗，維持 v{__version__}（{e}）"
    notes = rel.get("notes") or []
    text = f"已更新到 v{new_version}"
    if notes:
        text += "：\n" + "\n".join(f"  • {n}" for n in notes[:8])
    return True, text


def upgrade_engines(log=print):
    """把 yt-dlp、gallery-dl 升到最新（網站改版時常常要更新它們）。回傳 True/False。"""
    pkgs = " ".join(ENGINE_PACKAGES)
    log(f"更新下載引擎（{pkgs}）…")
    if paths.is_ios():
        # a-Shell：pip 是內建指令，要透過 os.system 叫它
        return os.system(f"pip install --upgrade {pkgs}") == 0
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", *ENGINE_PACKAGES]
    try:
        return subprocess.run(cmd).returncode == 0
    except OSError:
        return False


def _state_path():
    return paths.home() / STATE_FILE


def auto_update_due(now=None):
    state = jsonfile.read(_state_path(), {})
    last = state.get("last_check", 0) if isinstance(state, dict) else 0
    now = time.time() if now is None else now
    return now - float(last or 0) >= CHECK_EVERY


def mark_checked(now=None):
    jsonfile.write(_state_path(), {"last_check": time.time() if now is None else now})


def startup_check(cfg, is_online, say, fetch=_fetch, root=None):
    """電腦版視窗打開時在背景做：到了該檢查的時間就檢查，有新版就更新，告訴使用者重開才會生效。"""
    msg = maybe_auto_update(cfg, is_online, fetch=fetch, root=root)
    if msg:
        say(f"⇪ {msg}")
        say("→ 關掉 Magpie 再打開，就是新版")
    return msg


def maybe_auto_update(cfg, is_online, log=print, fetch=_fetch, root=None):
    """下載完之後順便做：有網路、到了該檢查的時間，才去檢查。回傳訊息或 None。"""
    if not cfg.get("auto_update", True) or not auto_update_due():
        return None
    if not is_online():
        return None
    mark_checked()
    updated, msg = update_app(log=lambda *_: None, fetch=fetch, root=root)
    if updated:
        upgrade_engines(log=lambda *_: None)
        return msg
    return None
