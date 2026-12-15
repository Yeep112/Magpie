"""下載一個網址的完整流程：判斷網站 → 依序試引擎 → 整理檔名 → 放到「照片待存區」或「檔案」。"""
import shutil
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__, convert, jsonfile, media, network, paths, postdate, queue, sites
from .engines import EngineError, Job, NeedLogin, Unsupported, cookie_file_for, cookie_warning, load_engines

_NET_WORDS = ("timed out", "timeout", "connection", "network", "name resolution", "unreachable",
              "temporary failure", "getaddrinfo", "ssl", "reset by peer")


@dataclass
class Result:
    url: str
    site: str = ""
    status: str = "failed"          # ok / queued / failed / need_login
    engine: str = ""
    files: list = field(default_factory=list)       # 最後存放的位置（字串）
    to_photos: int = 0
    to_files: int = 0
    message: str = ""
    notes: list = field(default_factory=list)
    preview: bool = False           # 只抓到網頁預覽圖（不是原檔）

    @property
    def ok(self):
        return self.status == "ok"

    def as_dict(self):
        return {"url": self.url, "site": self.site, "status": self.status, "engine": self.engine,
                "files": self.files, "to_photos": self.to_photos, "to_files": self.to_files,
                "message": self.message, "notes": self.notes}


def looks_like_network_error(text):
    low = str(text).lower()
    return any(w in low for w in _NET_WORDS)


def expand_short_url(url, opener=None, timeout=15):
    """pin.it/xxxx 這種短網址 → 轉址後的完整網址；失敗就回傳原本的網址（引擎多半也看得懂短網址）。"""
    if not sites.is_short(url):
        return url
    import urllib.request
    try:
        if opener is None:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                final = r.geturl()
        else:
            final = opener(url)
    except Exception:
        return url
    return final if final and final.startswith(("http://", "https://")) and final != url else url


def place(files, site, cfg):
    """下載好的檔案 → 照片待存區（inbox）或 downloads/<網站>/。回傳 (存放位置清單, 幾個去照片, 幾個去檔案)。"""
    placed, n_photo, n_file = [], 0, 0
    max_len = int(cfg.get("max_title_length", 60))
    # 「照片 app」只有 iPhone 有；電腦上一律放 downloads/<網站>
    use_inbox = cfg.get("save_to") == "photos" and paths.is_ios()
    for f in files:
        f = Path(f)
        stem = media.clean_name(f.stem, max_len + 30)
        if not stem.lower().startswith(site.key + "_"):
            stem = f"{site.key}_{stem}"
        name = stem + f.suffix.lower()
        if use_inbox and media.photo_ok(f):
            dest_dir = paths.inbox()
            n_photo += 1
            if cfg.get("keep_copy"):
                copy_dir = paths.downloads() / site.key
                copy_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(f), str(media.unique_path(copy_dir, name)))
        else:
            dest_dir = paths.downloads() / site.key
            dest_dir.mkdir(parents=True, exist_ok=True)
            n_file += 1
        target = media.unique_path(dest_dir, name)
        shutil.move(str(f), str(target))
        placed.append(str(target))
    return placed, n_photo, n_file


def grab(url, cfg, engines=None, is_online=None, log=print, run_command=None, expand=None):
    """下載一個網址。不會丟例外：結果都放在 Result 裡。"""
    site = sites.detect(url)
    res = Result(url=url, site=site.key)
    is_online = is_online or network.online
    if not is_online():
        queue.add(url)
        res.status = "queued"
        res.message = "目前沒有網路：已記下來，下次有網路時會自動下載"
        return res

    full = expand_short_url(url, opener=expand)
    if full != url:
        log(f"  展開短網址 → {full}")
        site = sites.detect(full) if sites.detect(full).key != "other" else site
        res.site = site.key
    engines = engines if engines is not None else load_engines()
    workdir = paths.tmp_dir() / uuid.uuid4().hex[:10]
    workdir.mkdir(parents=True, exist_ok=True)
    cookie = cookie_file_for(site, cfg)
    warn = cookie_warning(cookie, site) if cookie else ""
    errors, need_login = [], False
    try:
        for name in site.engines:
            engine = engines.get(name)
            if engine is None:
                continue
            ok, why = engine.available()
            if not ok:
                errors.append(f"{name}：{why}")
                continue
            job = Job(url=full, site=site, workdir=workdir, cfg=cfg, cookiefile=cookie, log=log,
                      run_command=run_command)
            log(f"  用 {name} 下載…")
            n_err = len(errors)
            downloads = []
            try:
                downloads = engine.download(job)
            except Unsupported as e:
                errors.append(f"{name}：{e}")
            except NeedLogin as e:
                need_login = True
                errors.append(f"{name}：需要登入（{e}）")
            except EngineError as e:
                errors.append(f"{name}：{e}")
            except Exception as e:                       # 引擎本身的 bug：換下一個，訊息留著
                errors.append(f"{name}：程式錯誤 {type(e).__name__}: {e}")
            files = [d.path for d in downloads if Path(d.path).is_file()]
            if files and cfg.get("post_date", False):
                dated = 0
                for d in downloads:
                    if d.date and Path(d.path).is_file():
                        dated += postdate.stamp(d.path, d.date, run=job.run)
                if dated:
                    log(f"  照片日期改成貼文時間（{time.strftime('%Y-%m-%d', time.localtime(downloads[0].date or time.time()))}）")
            if not files:
                if len(errors) == n_err:
                    errors.append(f"{name}：沒有檔案")
                log(f"  ✗ {errors[-1][:160]}")           # 換下一種方式之前，說一下為什麼失敗
                continue
            if cfg.get("save_to") == "photos" and paths.is_ios():
                # 全部都要進照片：照片 app 不收的影片、圖片格式先轉好（純聲音收不了，還是放「檔案」）
                files = [str(convert.to_photos_format(f, job.run, log)) if convert.needs_convert(f) else f
                         for f in files]
                if not cfg.get("post_date", False):
                    # 日期一律用現在：不然照片 app 會照影片上傳／貼文的時間排到很前面，看起來像沒存到
                    for f in files:
                        postdate.make_fresh(f, run=job.run)
            res.files, res.to_photos, res.to_files = place(files, site, cfg)
            res.engine = name
            res.status = "ok"
            res.notes = list(job.notes)
            if name == "ogmeta":                         # 備用方法：只有網頁預覽圖
                res.preview = True
                if site.login_hint and not cookie:
                    res.notes.append(f"提示：{site.login_hint}")
            elif site.login_hint and not cookie and len(res.files) == 1 and site.key == "instagram":
                # 沒登入時 Instagram 圖集常常只拿得到第一張
                res.notes.append("ℹ 只抓到 1 個：如果貼文不只 1 張，要放 Instagram 的 cookies（見 README「需要登入的網站」）")
            if warn:
                res.notes.append(warn)
            res.message = _ok_message(res)
            return res
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    detail = "\n    ".join(errors) if errors else "沒有可以用的下載方式"
    if need_login:
        res.status = "need_login"
        if cookie:                                       # 有 cookies 還是被要求登入：多半是失效了
            hint = warn or f"{site.label} 的 cookies 可能已經失效：請在電腦重新匯出，放進 Magpie/cookies"
        else:
            hint = site.login_hint or f"把 cookies 存成 Magpie/cookies/{site.key}.txt"
        res.message = f"需要登入才抓得到。{hint}\n    {detail}"
    elif looks_like_network_error(detail):
        queue.add(url, error=detail[:200])
        res.status = "queued"
        res.message = f"網路不穩，下載失敗：已記下來，之後自動重試\n    {detail}"
    else:
        res.message = f"下載失敗\n    {detail}"
        if site.login_hint and not cookie:
            res.message += f"\n  提示：{site.login_hint}"
    return res


def _ok_message(res):
    parts = []
    if res.to_photos:
        parts.append(f"{res.to_photos} 個要存進照片")
    if res.to_files:
        where = f"檔案 app（Magpie/downloads/{res.site}）" if paths.is_ios() else str(paths.downloads() / res.site)
        parts.append(f"{res.to_files} 個存到 {where}")
    return "完成：" + "、".join(parts)


def cleanup_tmp(max_age=3600, now=None):
    """清掉下載用的暫存資料夾（Magpie/tmp）。

    正常下載完就會刪掉自己的暫存資料夾；這裡處理被中斷留下來的（例如 iPhone 把 a-Shell 關掉、電腦當機）。
    max_age 秒以前的才刪，避免刪到另一個正在下載的；max_age=0 = 全部刪。回傳刪了幾個。
    """
    now = time.time() if now is None else now
    n = 0
    folder = paths.home() / "tmp"
    if not folder.is_dir():
        return 0
    for p in folder.iterdir():
        try:
            if max_age and now - p.stat().st_mtime < max_age:
                continue
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
            else:
                p.unlink()
            n += 1
        except OSError:
            pass
    return n


def cleanup_leftovers():
    """設定檔寫壞留下的 .broken、寫到一半的 .tmp：清掉。回傳刪了幾個。"""
    n = 0
    for p in paths.home().glob("*.json.*"):
        if p.suffix in (".broken", ".tmp"):
            try:
                p.unlink()
                n += 1
            except OSError:
                pass
    return n


def write_last_run(results, path=None):
    data = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "version": __version__,
        "inbox": len([p for p in paths.inbox().iterdir() if media.is_media(p)]),
        "results": [r.as_dict() for r in results],
    }
    jsonfile.write(path or paths.last_run_file(), data)
    return data


LEFTOVER_DIR = "未存進照片"


def stash_inbox():
    """捷徑開始新的一次下載前，把待存區裡上次沒存進照片的檔案（例如在選擇清單按了取消）
    移到 downloads/未存進照片，免得下次被一起存進照片；不刪掉，使用者還能在「檔案」app 找到。回傳移了幾個。"""
    inbox = paths.inbox()
    left = [p for p in sorted(inbox.iterdir()) if p.is_file()]
    if not left:
        return 0
    dest_dir = paths.downloads() / LEFTOVER_DIR
    dest_dir.mkdir(parents=True, exist_ok=True)
    for p in left:
        shutil.move(str(p), str(media.unique_path(dest_dir, p.name)))
    _note_leftover(len(left))
    return len(left)


LEFTOVER_LOG = "leftover_log.json"
LEFTOVER_LOG_KEEP = 10
RESTORE_MAX = 30                     # 直接按捷徑時一次最多放回幾個（太多的話選擇清單很長）


def _note_leftover(n, now=None):
    """記下「上次捷徑沒把檔案拿走」（給 doctor 看；只有時間和個數，沒有檔名）。"""
    log = jsonfile.read(paths.home() / LEFTOVER_LOG, [])
    log = log if isinstance(log, list) else []
    log.append({"time": time.time() if now is None else now, "count": n})
    jsonfile.write(paths.home() / LEFTOVER_LOG, log[-LEFTOVER_LOG_KEEP:])


def leftover_log():
    log = jsonfile.read(paths.home() / LEFTOVER_LOG, [])
    return [e for e in log if isinstance(e, dict)] if isinstance(log, list) else []


def restore_leftovers(limit=RESTORE_MAX):
    """直接按捷徑時：把 downloads/未存進照片 裡的照片、影片放回 inbox，讓捷徑這次一起存進照片（最新的先）。
    回傳 (放回幾個, 還剩幾個)。純聲音等照片收不了的不動。"""
    src = paths.downloads() / LEFTOVER_DIR
    if not src.is_dir():
        return 0, 0
    files = [p for p in src.iterdir() if p.is_file() and media.is_media(p) and media.photo_ok(p)]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    inbox = paths.inbox()
    moved = 0
    for p in files[:limit]:
        try:
            shutil.move(str(p), str(media.unique_path(inbox, p.name)))
            moved += 1
        except OSError:
            pass
    return moved, len(files) - moved


def finish_inbox(cfg=None):
    """照片已經存好之後清空待存區（捷徑裡是用 a-Shell 的 rm 做同樣的事；這個給手動 / 電腦用）。回傳刪了幾個。"""
    n = 0
    for p in sorted(paths.inbox().iterdir()):
        if p.is_file():
            p.unlink()
            n += 1
    return n
