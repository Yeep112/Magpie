"""電腦版：安裝下載引擎、建立桌面 / 開始選單的 Magpie 圖示、打開視窗。

Magpie.bat（Windows）和 Magpie.command（Mac）都是呼叫：python run.py launch
"""
import base64
import json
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
    """還沒裝的下載引擎。只看裝了沒（find_spec），不真的 import：yt-dlp 很大，import 要一兩秒，開視窗前不要等它。"""
    import importlib
    import importlib.util
    importlib.invalidate_caches()                    # 剛用 pip 裝好的也找得到
    missing = []
    for module, pkg in (("yt_dlp", "yt-dlp"), ("gallery_dl", "gallery-dl")):
        try:
            found = importlib.util.find_spec(module) is not None
        except (ImportError, ValueError):
            found = False
        if not found:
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
MARKER_VERSION = 3                 # 2 = 捷徑有程式 ID（v0.2.1）；3 = 加上工作列右鍵選單（v0.3.0）；舊的會自動重建

# 用 WScript.Shell 建捷徑，再用 Windows 的 IPropertyStore 寫入 System.AppUserModel.ID（WScript.Shell 做不到這一步）
_PS_HEAD = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -TypeDefinition @'
using System;
using System.Text;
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
  [ComImport, Guid("000214F9-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IShellLinkW {
    void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int cch, IntPtr pfd, uint flags);
    void GetIDList(out IntPtr ppidl); void SetIDList(IntPtr pidl);
    void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
    void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
    void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
    void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetHotkey(out short k); void SetHotkey(short k);
    void GetShowCmd(out int c); void SetShowCmd(int c);
    void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch, out int i);
    void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
    void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, uint r);
    void Resolve(IntPtr hwnd, uint flags);
    void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
  }
  [ComImport, Guid("92CA9DCD-5622-4bba-A805-5E9F541BD8C9"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IObjectArray { void GetCount(out uint c); void GetAt(uint i, ref Guid riid, [MarshalAs(UnmanagedType.Interface)] out object o); }
  [ComImport, Guid("5632b1a4-e38a-400a-928a-d4cd63230295"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IObjectCollection {
    void GetCount(out uint c); void GetAt(uint i, ref Guid riid, [MarshalAs(UnmanagedType.Interface)] out object o);
    void AddObject([MarshalAs(UnmanagedType.Interface)] object o);
    void AddFromArray([MarshalAs(UnmanagedType.Interface)] IObjectArray a);
    void RemoveObjectAt(uint i); void Clear();
  }
  [ComImport, Guid("2d3468c1-36a7-43b6-ac24-d3f02fd9607a")] class CEnumerableObjectCollection {}
  [ComImport, Guid("6332DEBF-87B5-4670-90C0-5E57B408A49E"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface ICustomDestinationList {
    void SetAppID([MarshalAs(UnmanagedType.LPWStr)] string id);
    [PreserveSig] int BeginList(out uint max, ref Guid riid, [MarshalAs(UnmanagedType.Interface)] out object removed);
    [PreserveSig] int AppendCategory([MarshalAs(UnmanagedType.LPWStr)] string name, [MarshalAs(UnmanagedType.Interface)] IObjectArray a);
    void AppendKnownCategory(int c);
    [PreserveSig] int AddUserTasks([MarshalAs(UnmanagedType.Interface)] IObjectArray a);
    [PreserveSig] int CommitList();
    void GetRemovedDestinations(ref Guid riid, [MarshalAs(UnmanagedType.Interface)] out object o);
    void DeleteList([MarshalAs(UnmanagedType.LPWStr)] string id);
    void AbortList();
  }
  [ComImport, Guid("77f10cf0-3db5-4966-b520-b7c54fd35ed6")] class CDestinationList {}

  // 工作列圖示按右鍵出現的「工作」（Jump List）
  public static string SetTasks(string appId, string[] titles, string[] targets, string[] args, string icon) {
    var list = (ICustomDestinationList)new CDestinationList();
    list.SetAppID(appId);
    uint max; object removed; Guid iid = typeof(IObjectArray).GUID;
    Marshal.ThrowExceptionForHR(list.BeginList(out max, ref iid, out removed));
    var coll = (IObjectCollection)new CEnumerableObjectCollection();
    var titleKey = new PROPERTYKEY(); titleKey.fmtid = new Guid("F29F85E0-4FF9-1068-AB91-08002B27B3D9"); titleKey.pid = 2;
    for (int i = 0; i < titles.Length; i++) {
      var link = (IShellLinkW)new CShellLink();
      link.SetPath(targets[i]);
      link.SetArguments(args[i]);
      link.SetIconLocation(icon, 0);
      link.SetDescription(titles[i]);
      var store = (IPropertyStore)link;
      var pv = new PROPVARIANT(); pv.vt = 31; pv.p = Marshal.StringToCoTaskMemUni(titles[i]);
      try { Marshal.ThrowExceptionForHR(store.SetValue(ref titleKey, ref pv)); Marshal.ThrowExceptionForHR(store.Commit()); }
      finally { Marshal.FreeCoTaskMem(pv.p); }
      coll.AddObject(link);
    }
    Marshal.ThrowExceptionForHR(list.AddUserTasks((IObjectArray)coll));
    Marshal.ThrowExceptionForHR(list.CommitList());
    return "ok";
  }
  public static void DeleteTasks(string appId) {
    var list = (ICustomDestinationList)new CDestinationList();
    list.DeleteList(appId);
  }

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
"""

_PS_BODY = r"""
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
if ($env:MAGPIE_JUMP_JSON) {
  try {
    $t = $env:MAGPIE_JUMP_JSON | ConvertFrom-Json
    $r = [MagpieLnk]::SetTasks($env:MAGPIE_APP_ID, [string[]]$t.titles, [string[]]$t.targets, [string[]]$t.args, $env:MAGPIE_LNK_ICON)
    $made += ('jump|' + $r)
  } catch { $made += ('jump|' + $_.Exception.Message) }
}
$made -join "`n"
"""


_PS_SCRIPT = _PS_HEAD + _PS_BODY


def _powershell(script, env):
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                           "-EncodedCommand", encoded], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def delete_jump_list(app_id=APP_ID):
    """拿掉工作列右鍵選單（測試清理用）。"""
    if not sys.platform.startswith("win"):
        return False
    p = _powershell(_PS_HEAD + "\n[MagpieLnk]::DeleteTasks($env:MAGPIE_APP_ID)\n", dict(os.environ, MAGPIE_APP_ID=app_id))
    return p.returncode == 0


def jump_tasks(root=ROOT):
    """工作列圖示按右鍵的選單。"""
    py = str(gui_python())
    run = f'"{Path(root) / "run.py"}"'
    explorer = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "explorer.exe")
    tasks = [
        ("下載剪貼簿裡的網址", py, f"{run} gui --grab-clipboard"),
        ("補下載離線連結", py, f"{run} gui --run-queue"),
        ("最近下載", py, f"{run} gui --history"),
        ("開啟下載資料夾", explorer, f'"{paths.downloads()}"'),
    ]
    return {"titles": [t[0] for t in tasks], "targets": [t[1] for t in tasks], "args": [t[2] for t in tasks]}


def shortcut_env(root=ROOT):
    return {
        "MAGPIE_LNK_TARGET": str(gui_python()),
        "MAGPIE_LNK_ARGS": f'"{Path(root) / "run.py"}" gui',
        "MAGPIE_LNK_DIR": str(root),
        "MAGPIE_LNK_ICON": str(Path(root) / "assets" / "magpie.ico"),
        "MAGPIE_APP_ID": APP_ID,
        "MAGPIE_JUMP_JSON": json.dumps(jump_tasks(root), ensure_ascii=False),
    }


def create_shortcuts(root=ROOT, out=print, folders=None, remember=True, app_id=APP_ID):
    """Windows：在桌面和開始選單建立有 Magpie 圖示、可以釘選到工作列的捷徑。回傳建立的路徑清單。

    folders：放捷徑的資料夾（測試用）；None = 桌面 + 開始選單。
    """
    if not sys.platform.startswith("win"):
        out("（桌面圖示目前只在 Windows 自動建立；Mac 請雙擊 Magpie.command）")
        return []
    env = dict(os.environ, **shortcut_env(root))
    env["MAGPIE_APP_ID"] = app_id
    if folders:
        env["MAGPIE_LNK_DIRS"] = "|".join(str(f) for f in folders)
    try:
        p = _powershell(_PS_SCRIPT, env)
    except OSError as e:
        out(f"✗ 建立桌面圖示失敗：{e}")
        return []
    if p.returncode != 0:
        out("✗ 建立桌面圖示失敗：" + p.stderr.decode("utf-8", "replace").strip()[:500])
        return []
    made, ids, jump = [], [], ""
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith("jump|"):
            jump = line.strip()[5:]
        elif "|" in line:
            path, app_id = line.strip().rsplit("|", 1)
            made.append(path)
            ids.append(app_id)
    if jump and jump != "ok":
        out(f"⚠ 工作列右鍵選單沒設定成功：{jump[:200]}")
    if any(i != app_id for i in ids):
        out("⚠ 捷徑建好了，但沒寫進程式 ID：釘選到工作列可能會變成 Python 的圖示")
    if remember and made:
        jsonfile.write(paths.home() / MARKER, {"shortcuts": made, "target": env["MAGPIE_LNK_TARGET"],
                                              "version": MARKER_VERSION, "app_id": ids, "jump": jump})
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
