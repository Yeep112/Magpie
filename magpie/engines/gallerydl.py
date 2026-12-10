"""gallery-dl：Instagram 貼文 / 圖集、Pinterest（含 GIF 原檔）、X、Threads…以照片為主的網站。"""
import logging
import time
from pathlib import Path

from . import Download, EngineError, NeedLogin, Unsupported
from .. import media

NAME = "gallerydl"

# gallery-dl 的結束碼是位元組合：16 = 需要登入 / 沒有權限，8 = 找不到，4 = 網路錯誤
_AUTH = 16
_NOT_FOUND = 8


def available():
    try:
        import gallery_dl  # noqa: F401
        from gallery_dl.version import __version__
    except ImportError:
        return False, "沒有安裝 gallery-dl（在 a-Shell 打：pip install gallery-dl）"
    return True, __version__


class _Collect(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.messages = []

    def emit(self, record):
        try:
            self.messages.append(record.getMessage())
        except Exception:
            pass


def configure(job):
    from gallery_dl import config
    config.clear()
    ex = ("extractor",)
    config.set(ex, "base-directory", str(job.workdir))
    config.set(ex, "directory", [])           # 不分子資料夾，全部放在工作資料夾
    config.set(ex, "skip", False)
    config.set(ex, "image-range", "1-200")    # 一次最多 200 個
    config.set(ex, "timeout", 30.0)
    config.set(ex, "retries", 3)
    config.set(("output",), "mode", "null")
    config.set(ex, "postprocessors", [{"name": "mtime"}])   # 檔案的修改時間 = 貼文時間（Magpie 再寫進照片的日期）    # 不要把每個檔案的完整路徑印滿 a-Shell 畫面（Magpie 自己會報結果）
    if job.cookiefile:
        config.set(ex, "cookies", str(job.cookiefile))


def _post_date(path, started):
    """gallery-dl 的 mtime 後處理把檔案時間改成貼文時間；比下載開始早一小時以上才算（不然就是不知道）。"""
    try:
        m = Path(path).stat().st_mtime
    except OSError:
        return 0
    return m if m < started - 3600 else 0


def download(job):
    ok, why = available()
    if not ok:
        raise EngineError(why)
    from gallery_dl import exception
    from gallery_dl import job as gjob

    configure(job)
    started = time.time()
    before = set(Path(job.workdir).rglob("*"))
    try:
        dl = gjob.DownloadJob(job.url)
    except exception.NoExtractorError:
        raise Unsupported("gallery-dl 不支援這個網址") from None

    handler = _Collect()
    root = logging.getLogger()
    root.addHandler(handler)
    try:
        status = dl.run() or 0
    except Exception as e:
        raise EngineError(f"gallery-dl 出錯：{e}") from None
    finally:
        root.removeHandler(handler)

    files = media.new_files(job.workdir, before)
    if files:
        return [Download(path=f, date=_post_date(f, started)) for f in files]
    detail = "；".join(m for m in handler.messages if m)[:300]
    if status & _AUTH:
        raise NeedLogin(detail or "這篇需要登入才看得到")
    if status & _NOT_FOUND:
        raise EngineError(detail or "找不到這篇（可能被刪除或設成私人）")
    raise EngineError(detail or "gallery-dl 沒有下載到任何檔案")
