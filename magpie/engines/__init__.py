"""下載引擎。

每個引擎是一個模組，提供：
  NAME                 代號（sites.py 裡用的名字）
  available()          → (True, 版本) 或 (False, 為什麼不能用)
  download(job)        → 下載到 job.workdir，回傳 [Download, ...]；不支援這個網址丟 Unsupported，要登入丟 NeedLogin

要加新的下載方式：在這個資料夾加一個模組，然後放進下面的 ENGINES。
"""
import os
import shlex
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .. import paths


class EngineError(Exception):
    """下載失敗（訊息給人看，用中文）。"""


class Unsupported(EngineError):
    """這個引擎不認得這個網址：換下一個引擎試。"""


class NeedLogin(EngineError):
    """網站要求登入。"""


@dataclass
class Download:
    path: Path
    title: str = ""
    note: str = ""
    date: float = 0                     # 貼文發布的時間（Unix 時間；0 = 不知道）


@dataclass
class Job:
    url: str
    site: object
    workdir: Path
    cfg: dict
    cookiefile: Path = None
    log: object = print
    run_command: object = None          # 執行外部指令（ffmpeg）的函式；None = 用 default_runner
    notes: list = field(default_factory=list)

    def run(self, args, stdout_path=None):
        runner = self.run_command or default_runner
        if stdout_path is None:
            return runner(args)
        return runner(args, stdout_path=stdout_path)


def default_runner(args, stdout_path=None):
    """執行外部指令，回傳結束碼。stdout_path：把輸出寫進這個檔案（例如 ffprobe 的影片長度）。

    iPhone（a-Shell）：ffmpeg 是 a-Shell 內建的指令，不是一個檔案，subprocess 找不到；要用 os.system 交給 a-Shell。
    電腦：一般的 subprocess；PATH 裡沒有這個程式就回傳 127。
    """
    if paths.is_ios():
        cmd = " ".join(shlex.quote(str(a)) for a in args)
        if stdout_path:
            cmd += " > " + shlex.quote(str(stdout_path))
        return os.system(cmd)
    exe = shutil.which(str(args[0]))
    if not exe:
        return 127
    try:
        if stdout_path:
            with open(stdout_path, "wb") as out:
                return subprocess.run([exe] + [str(a) for a in args[1:]], stdout=out,
                                      stderr=subprocess.PIPE).returncode
        return subprocess.run([exe] + [str(a) for a in args[1:]], stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE).returncode
    except OSError:
        return 127


def cookie_file_for(site, cfg, folder=None):
    """Magpie/cookies/<網站>.txt 存在、而且設定允許，就回傳它。"""
    if not cfg.get("use_cookies", True):
        return None
    folder = Path(folder) if folder else paths.cookies_dir()
    for name in (f"{site.key}.txt", f"{site.key}_cookies.txt"):
        p = folder / name
        if p.is_file() and p.stat().st_size > 0:
            return p
    # 匯出的檔名不用改：www.instagram.com_cookies.txt、instagram.txt.txt 這種也認得
    for p in sorted(folder.iterdir()) if folder.is_dir() else ():
        if p.is_file() and p.stat().st_size > 0 and cookie_site_key(p.name) == site.key:
            return p
    p = folder / "cookies.txt"
    if p.is_file() and p.stat().st_size > 0:
        return p
    return None


# 各網站代表「有登入」的 cookie 名稱：看它們的到期時間，提早提醒重新匯出
AUTH_COOKIES = {
    "instagram": ("sessionid",), "threads": ("sessionid",), "x": ("auth_token",),
    "facebook": ("xs", "c_user"), "tiktok": ("sessionid", "sid_tt"), "pinterest": ("_pinterest_sess",),
    "youtube": ("__Secure-3PSID", "SID"), "weverse": ("we2_access_token", "we2_refresh_token"),
}
WARN_DAYS = 7


def cookie_status(path, site_key, now=None):
    """cookies 檔的登入狀態：("ok", 到期時間) / ("soon", 到期時間) / ("expired", 到期時間) / ("no_login", None) /
    ("unknown", None)（不知道這個網站看哪個 cookie，或是只在瀏覽器開著時有效的 cookie）。只讀名稱和到期時間，不讀內容。"""
    import time as _time
    names = AUTH_COOKIES.get(site_key)
    if not names:
        return "unknown", None
    now = _time.time() if now is None else now
    found, expiries = False, []
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "unknown", None
    for line in lines:
        if line.startswith("#HttpOnly_"):
            line = line[len("#HttpOnly_"):]
        elif not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 7 or parts[5] not in names:
            continue
        found = True
        try:
            exp = float(parts[4])
        except ValueError:
            continue
        if exp > 0:
            expiries.append(exp)
    if not found:
        return "no_login", None
    if not expiries:
        return "unknown", None
    exp = min(expiries)
    if exp <= now:
        return "expired", exp
    if exp - now <= WARN_DAYS * 86400:
        return "soon", exp
    return "ok", exp


def cookie_warning(path, site, now=None):
    """要提醒使用者的一句話（以 ⚠ 開頭）；沒問題回傳空字串。"""
    import time as _time
    state, exp = cookie_status(path, site.key, now)
    if state == "expired":
        return f"⚠ {site.label} 的 cookies 已經過期：請在電腦重新匯出，放進 Magpie/cookies"
    if state == "soon":
        days = max(1, int((exp - (_time.time() if now is None else now)) // 86400))
        return f"⚠ {site.label} 的 cookies 再 {days} 天過期：記得重新匯出"
    if state == "no_login":
        return (f"⚠ {site.label} 的 cookies 裡沒有登入資訊（匯出時可能沒登入，或是用手機匯出的："
                f"手機的 Safari 拿不到登入 cookie）：在電腦登入後重新匯出")
    return ""


def cookie_site_key(filename):
    """cookies 檔名是哪個網站的（看檔名裡有沒有網站名稱或網域）；認不出來回傳 None。"""
    from . import _sites
    import re
    low = filename.lower()
    if not low.endswith(".txt"):
        return None
    stem = re.sub(r"(\.txt)+$", "", low)
    tokens = set(re.split(r"[^a-z0-9]+", stem))
    for site in _sites().SITES:
        names = {site.key} | {d.split(".")[0] for d in site.domains}
        # 短的名字（x、fb）要整段相同才算，長的（instagram）出現在檔名裡就算
        if any(n in tokens or (len(n) > 3 and n in stem) for n in names):
            return site.key
    return None


def _sites():
    from .. import sites
    return sites


def load_engines():
    from . import gallerydl, ogmeta, threads, weverse, ytdlp
    return {m.NAME: m for m in (ytdlp, gallerydl, threads, weverse, ogmeta)}
