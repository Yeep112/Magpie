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


APP_ID = "Yeep112.Magpie"          # 視窗和捷徑共用的程式 ID：釘選到工作列時才會用 Magpie 的圖示、點了打得開
MARKER_VERSION = 2                 # 2 = 捷徑有程式 ID（v0.2.1 起）；舊的捷徑會自動重建

# 用 WScript.Shell 建捷徑，再用 Windows 的 IPropertyStore 寫入 System.AppUserModel.ID（WScript.Shell 做不到這一步）
_PS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class MagpieLnk {
  [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class CShellLink {}
  [ComImport, Guid("0000010b-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IPersistFile {
    void GetClassID(out Guid g); [PreserveSig] int IsDirty();
    void Load([MarshalAs(UnmanagedType.LPWStr)] string f, uint mode);
    void Save([MarshalAs(UnmanagedType.LPWStr)] string f, bool remember);
    void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string f);
    void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string f);
  }
  [StructLayout(LayoutKind.Sequential, Pack = 4)] struct PROPERTYKEY { public Guid fmtid; public uint pid; }
  [StructLayout(LayoutKind.Explicit)] struct PROPVARIANT { [FieldOffset(0)] public ushort vt; [FieldOffset(8)] public IntPtr p; }
  [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IPropertyStore {
    [PreserveSig] int GetCount(out uint c);
    [PreserveSig] int GetAt(uint i, out PROPERTYKEY k);
    [PreserveSig] int GetValue(ref PROPERTYKEY k, out PROPVARIANT v);
    [PreserveSig] int SetValue(ref PROPERTYKEY k, ref PROPVARIANT v);
    [PreserveSig] int Commit();
  }
  static PROPERTYKEY Key() { var k = new PROPERTYKEY(); k.fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"); k.pid = 5; return k; }
  public static string SetAppId(string path, string appId) {
    var link = (IPersistFile)new CShellLink();
    link.Load(path, 2);
    var store = (IPropertyStore)link;
    var key = Key();
    var pv = new PROPVARIANT(); pv.vt = 31; pv.p = Marshal.StringToCoTaskMemUni(appId);
    try {
      Marshal.ThrowExceptionForHR(store.SetValue(ref key, ref pv));
      Marshal.ThrowExceptionForHR(store.Commit());
    } finally { Marshal.FreeCoTaskMem(pv.p); }
    link.Save(path, true);
    var link2 = (IPersistFile)new CShellLink();
    link2.Load(path, 0);
    PROPVARIANT got;
    Marshal.ThrowExceptionForHR(((IPropertyStore)link2).GetValue(ref key, out got));
    return got.vt == 31 ? Marshal.PtrToStringUni(got.p) : "";
  }
}
'@
$ws = New-Object -ComObject WScript.Shell
$dirs = if ($env:MAGPIE_LNK_DIRS) { $env:MAGPIE_LNK_DIRS -split '\|' } else {
  @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs')) }
$made = @()
foreach ($dir in $dirs) {
  if (-not $dir) { continue }
  $p = Join-Path $dir 'Magpie.lnk'
  $s = $ws.CreateShortcut($p)
  $s.TargetPath = $env:MAGPIE_LNK_TARGET
  $s.Arguments = $env:MAGPIE_LNK_ARGS
  $s.WorkingDirectory = $env:MAGPIE_LNK_DIR
  $s.IconLocation = $env:MAGPIE_LNK_ICON + ',0'
  $s.Description = 'Magpie downloader'
  $s.Save()
  $id = [MagpieLnk]::SetAppId($p, $env:MAGPIE_APP_ID)
  $made += ($p + '|' + $id)
}
$made -join "`n"
"""


def shortcut_env(root=ROOT):
    return {
        "MAGPIE_LNK_TARGET": str(gui_python()),
        "MAGPIE_LNK_ARGS": f'"{Path(root) / "run.py"}" gui',
        "MAGPIE_LNK_DIR": str(root),
        "MAGPIE_LNK_ICON": str(Path(root) / "assets" / "magpie.ico"),
        "MAGPIE_APP_ID": APP_ID,
    }


def create_shortcuts(root=ROOT, out=print, folders=None, remember=True):
    """Windows：在桌面和開始選單建立有 Magpie 圖示、可以釘選到工作列的捷徑。回傳建立的路徑清單。

    folders：放捷徑的資料夾（測試用）；None = 桌面 + 開始選單。
    """
    if not sys.platform.startswith("win"):
        out("（桌面圖示目前只在 Windows 自動建立；Mac 請雙擊 Magpie.command）")
        return []
    encoded = base64.b64encode(_PS_SCRIPT.encode("utf-16-le")).decode("ascii")
    env = dict(os.environ, **shortcut_env(root))
    if folders:
        env["MAGPIE_LNK_DIRS"] = "|".join(str(f) for f in folders)
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                            "-EncodedCommand", encoded], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        out(f"✗ 建立桌面圖示失敗：{e}")
        return []
    if p.returncode != 0:
        out("✗ 建立桌面圖示失敗：" + p.stderr.decode("utf-8", "replace").strip()[:500])
        return []
    made, ids = [], []
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        if "|" in line:
            path, app_id = line.strip().rsplit("|", 1)
            made.append(path)
            ids.append(app_id)
    if any(i != APP_ID for i in ids):
        out("⚠ 捷徑建好了，但沒寫進程式 ID：釘選到工作列可能會變成 Python 的圖示")
    if remember and made:
        jsonfile.write(paths.home() / MARKER, {"shortcuts": made, "target": env["MAGPIE_LNK_TARGET"],
                                              "version": MARKER_VERSION, "app_id": ids})
    for m in made:
        out(f"✓ 建立圖示：{m}")
    return made


def shortcuts_ok():
    data = jsonfile.read(paths.home() / MARKER, {})
    made = data.get("shortcuts", []) if isinstance(data, dict) else []
    return (bool(made) and all(Path(m).exists() for m in made) and data.get("target") == str(gui_python())
            and data.get("version") == MARKER_VERSION)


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
