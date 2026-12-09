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

    def run(self, args):
        return (self.run_command or default_runner)(args)


def default_runner(args):
    """執行外部指令，回傳結束碼。

    iPhone（a-Shell）：ffmpeg 是 a-Shell 內建的指令，不是一個檔案，subprocess 找不到；要用 os.system 交給 a-Shell。
    電腦：一般的 subprocess；PATH 裡沒有這個程式就回傳 127。
    """
    if paths.is_ios():
        return os.system(" ".join(shlex.quote(str(a)) for a in args))
    exe = shutil.which(str(args[0]))
    if not exe:
        return 127
    try:
        return subprocess.run([exe] + [str(a) for a in args[1:]], stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE).returncode
    except OSError:
        return 127


def cookie_file_for(site, cfg, folder=None):
    """Magpie/cookies/<網站>.txt 存在、而且設定允許，就回傳它。"""
    if not cfg.get("use_cookies", True):
        return None
    folder = Path(folder) if folder else paths.cookies_dir()
    for name in (f"{site.key}.txt", f"{site.key}_cookies.txt", "cookies.txt"):
        p = folder / name
        if p.is_file() and p.stat().st_size > 0:
            return p
    return None


def load_engines():
    from . import gallerydl, ogmeta, ytdlp
    return {m.NAME: m for m in (ytdlp, gallerydl, ogmeta)}
