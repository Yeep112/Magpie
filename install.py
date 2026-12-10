"""Magpie 第一次安裝（在 iPhone 的 a-Shell 裡執行）。

在 a-Shell 貼上這一行（a-Shell 不支援用 && 把指令接在一起）：
  python -c "import urllib.request as u;exec(u.urlopen('https://raw.githubusercontent.com/Yeep112/Magpie/main/install.py').read())"
或分兩次打：
  curl -L https://raw.githubusercontent.com/Yeep112/Magpie/main/install.py -o install.py
  python install.py

「Magpie」捷徑（第 2 版起）沒裝 Magpie 時也會自動下載這個檔案來安裝，裝好接著下載分享的網址；
這時後面會帶捷徑的參數（--shortcut-version 2 "網址"）。

會做的事：
  1. 從 GitHub 的 main 下載 Magpie，放到 ~/Documents/Magpie/app
  2. 安裝下載引擎 yt-dlp、gallery-dl（免費、開源）
  3. 建好資料夾；從捷徑來的話接著下載
重複執行也沒關係（等於重新安裝最新版；設定和下載的檔案不會動）。
沒有網路時裝不了：從捷徑來的網址會先記進離線佇列，下次有網路、裝好之後自動補下載。
"""
import importlib
import io
import json
import os
import platform
import re
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

REPO = "Yeep112/Magpie"
ZIP_URL = f"https://github.com/{REPO}/archive/refs/heads/main.zip"


def _home():
    return Path(os.environ.get("MAGPIE_HOME") or Path.home() / "Documents" / "Magpie")


def _from_shortcut(argv):
    return "--shortcut" in argv or "--shortcut-version" in argv


def _on_iphone():
    return sys.platform == "ios" or (sys.platform == "darwin" and platform.machine().startswith(("iPhone", "iPad")))


def _back_to_shortcuts():
    """跳回捷徑 app（捷徑在「等待返回」）。只在 iPhone 上做；a-Shell 的 open 是內建指令，要用 os.system。"""
    if _on_iphone():
        os.system("open shortcuts://")


def _remember_offline(home, argv):
    """沒網路裝不了時，把捷徑傳來的網址記進離線佇列（格式和 magpie/queue.py 一樣），裝好後自動補下載。"""
    urls = []
    for a in argv:
        for u in re.findall(r"https?://[^\s\"'“”‘’<>]+", a):
            u = u.rstrip(".,;:!?)）】」”’。，、！？")
            if u not in urls:
                urls.append(u)
    if not urls:
        return 0
    path = home / "queue.json"
    try:
        items = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        if not isinstance(items, list):
            items = []
    except (OSError, ValueError):
        items = []
    known = {it.get("url") for it in items if isinstance(it, dict)}
    now = time.strftime("%Y-%m-%d %H:%M")
    added = 0
    for u in urls:
        if u not in known:
            items.append({"url": u, "added": now, "tries": 0, "last_error": "還沒安裝好 Magpie（沒有網路）"})
            added += 1
    home.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    return added


def _fail(home, argv, message):
    print(f"✗ {message}")
    if _from_shortcut(argv):
        n = _remember_offline(home, argv)
        note = f"，{n} 個連結先記下來，裝好後自動下載" if n else ""
        home.mkdir(parents=True, exist_ok=True)
        (home / "notice.txt").write_text(f"✗ 第一次使用要有網路才能安裝 Magpie{note}\n", encoding="utf-8")
        _back_to_shortcuts()
    return 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    home = _home()
    app = home / "app"
    print(f"下載 Magpie（{ZIP_URL}）…")
    try:
        req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "Magpie-installer"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
    except Exception as e:
        return _fail(home, argv, f"下載失敗：{e}\n  請確認有網路，再執行一次。")

    staging = home / "app.new"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        top = names[0].split("/")[0] + "/"
        for name in names:
            rel = name[len(top):] if name.startswith(top) else ""
            if not rel or name.endswith("/") or ".." in Path(rel).parts:
                continue
            dest = staging / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(name) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
    if not (staging / "run.py").is_file():
        shutil.rmtree(staging, ignore_errors=True)
        return _fail(home, argv, "下載的檔案不完整，請再執行一次。")
    old = home / "app.old"
    shutil.rmtree(old, ignore_errors=True)
    if app.exists():
        app.rename(old)
    staging.rename(app)
    shutil.rmtree(old, ignore_errors=True)
    print(f"✓ 程式放在 {app}")

    sys.path.insert(0, str(app))
    from magpie.cli import main as magpie_main
    code = magpie_main(["setup"])
    if not argv:
        return code
    importlib.invalidate_caches()           # 剛用 pip 裝好的 yt-dlp、gallery-dl 要讓這次的 Python 找得到
    print("\n接著下載捷徑傳來的網址…")
    return magpie_main(argv)


if __name__ == "__main__":
    sys.exit(main())
