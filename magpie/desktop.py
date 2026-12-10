"""電腦版：安裝下載引擎、建立桌面 / 開始選單的 Magpie 圖示、打開視窗。

Magpie.bat（Windows）和 Magpie.command（Mac）都是呼叫：python run.py launch
"""
import base64
import os
import subprocess
import sys
from pathlib import Path

from . import jsonfile, paths

ROOT = Path(__file__).resolve().parent.parent
ICON_ICO = ROOT / "assets" / "magpie.ico"
ICON_PNG = ROOT / "assets" / "magpie.png"
MARKER = "desktop_shortcut.json"


def engines_missing():
    missing = []
    for module, pkg in (("yt_dlp", "yt-dlp"), ("gallery_dl", "gallery-dl")):
        try:
            __import__(module)
        except ImportError:
            missing.append(pkg)
    return missing


def install_engines(out=print):
    """沒裝 yt-dlp / gallery-dl 就裝（要網路）。回傳 True = 都有了。"""
    missing = engines_missing()
    if not missing:
        return True
    out(f"第一次使用：安裝下載引擎 {'、'.join(missing)}（需要網路，約 1 分鐘）…")
    base = [sys.executable, "-m", "pip", "install", "--upgrade", *missing]
    for extra in ([], ["--user"]):
        try:
            if subprocess.run(base + extra).returncode == 0:
                return not engines_missing()
        except OSError:
            break
    out("✗ 下載引擎沒裝成功（可能沒網路）。視窗還是會打開，之後按「更新下載引擎」再裝。")
    return False


def gui_python():
    """打開視窗用的 Python：Windows 用 pythonw.exe（不會多一個黑色視窗）。"""
    exe = Path(sys.executable)
    if sys.platform.startswith("win"):
        w = exe.with_name("pythonw.exe")
        if w.exists():
            return w
    return exe


_PS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ws = New-Object -ComObject WScript.Shell
$made = @()
foreach ($dir in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {
  if (-not $dir) { continue }
  $p = Join-Path $dir 'Magpie.lnk'
  $s = $ws.CreateShortcut($p)
  $s.TargetPath = $env:MAGPIE_LNK_TARGET
  $s.Arguments = $env:MAGPIE_LNK_ARGS
  $s.WorkingDirectory = $env:MAGPIE_LNK_DIR
  $s.IconLocation = $env:MAGPIE_LNK_ICON + ',0'
  $s.Description = 'Magpie downloader'
  $s.Save()
  $made += $p
}
$made -join "`n"
"""


def shortcut_env(root=ROOT):
    return {
        "MAGPIE_LNK_TARGET": str(gui_python()),
        "MAGPIE_LNK_ARGS": f'"{Path(root) / "run.py"}" gui',
        "MAGPIE_LNK_DIR": str(root),
        "MAGPIE_LNK_ICON": str(Path(root) / "assets" / "magpie.ico"),
    }


def create_shortcuts(root=ROOT, out=print):
    """Windows：在桌面和開始選單建立有 Magpie 圖示的捷徑。回傳建立的路徑清單。"""
    if not sys.platform.startswith("win"):
        out("（桌面圖示目前只在 Windows 自動建立；Mac 請雙擊 Magpie.command）")
        return []
    encoded = base64.b64encode(_PS_SCRIPT.encode("utf-16-le")).decode("ascii")
    env = dict(os.environ, **shortcut_env(root))
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                            "-EncodedCommand", encoded], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        out(f"✗ 建立桌面圖示失敗：{e}")
        return []
    if p.returncode != 0:
        out("✗ 建立桌面圖示失敗：" + p.stderr.decode("utf-8", "replace").strip()[:300])
        return []
    made = [line.strip() for line in p.stdout.decode("utf-8", "replace").splitlines() if line.strip()]
    jsonfile.write(paths.home() / MARKER, {"shortcuts": made, "target": env["MAGPIE_LNK_TARGET"]})
    for m in made:
        out(f"✓ 建立圖示：{m}")
    return made


def shortcuts_ok():
    data = jsonfile.read(paths.home() / MARKER, {})
    made = data.get("shortcuts", []) if isinstance(data, dict) else []
    return bool(made) and all(Path(m).exists() for m in made) and data.get("target") == str(gui_python())


def launch_gui(root=ROOT):
    """在背景打開視窗（不佔用這個命令列視窗）。"""
    args = [str(gui_python()), str(Path(root) / "run.py"), "gui"]
    kw = {"cwd": str(root), "close_fds": True}
    if sys.platform.startswith("win"):
        kw["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    subprocess.Popen(args, **kw)


def launch(out=print):
    install_engines(out)
    if not shortcuts_ok():
        create_shortcuts(out=out)
    launch_gui()
    return 0
