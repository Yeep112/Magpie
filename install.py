"""Magpie 第一次安裝（在 iPhone 的 a-Shell 裡執行）。

在 a-Shell 貼上這一行（a-Shell 不支援用 && 把指令接在一起）：
  python -c "import urllib.request as u;exec(u.urlopen('https://raw.githubusercontent.com/Yeep112/Magpie/main/install.py').read())"
或分兩次打：
  curl -L https://raw.githubusercontent.com/Yeep112/Magpie/main/install.py -o install.py
  python install.py

會做的事：
  1. 從 GitHub 的 main 下載 Magpie，放到 ~/Documents/Magpie/app
  2. 安裝下載引擎 yt-dlp、gallery-dl（免費、開源）
  3. 建好資料夾、印出捷徑要用的指令
重複執行也沒關係（等於重新安裝最新版；設定和下載的檔案不會動）。
"""
import io
import os
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

REPO = "Yeep112/Magpie"
ZIP_URL = f"https://github.com/{REPO}/archive/refs/heads/main.zip"


def main():
    home = Path(os.environ.get("MAGPIE_HOME") or Path.home() / "Documents" / "Magpie")
    app = home / "app"
    print(f"下載 Magpie（{ZIP_URL}）…")
    try:
        req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "Magpie-installer"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
    except Exception as e:
        print(f"✗ 下載失敗：{e}\n  請確認有網路，再執行一次。")
        return 1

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
        print("✗ 下載的檔案不完整，請再執行一次。")
        return 1
    old = home / "app.old"
    shutil.rmtree(old, ignore_errors=True)
    if app.exists():
        app.rename(old)
    staging.rename(app)
    shutil.rmtree(old, ignore_errors=True)
    print(f"✓ 程式放在 {app}")

    sys.path.insert(0, str(app))
    from magpie.cli import main as magpie_main
    return magpie_main(["setup"])


if __name__ == "__main__":
    sys.exit(main())
