"""yt-dlp：YouTube、Facebook、Instagram Reels、Weverse 影片、TikTok…

在 iPhone 上 yt-dlp 叫不到 ffmpeg（a-Shell 的 ffmpeg 是內建指令），高畫質的「影像」和「聲音」會分成兩個檔；
這裡自己用 ffmpeg 合成一個 mp4。合成失敗就改抓單一檔的版本（畫質可能比較低，但一定有聲音）。
電腦上根本沒有 ffmpeg 時，一開始就選本身有聲音的單一檔（不然每部高畫質影片都要下載兩次）。
"""
import re
import shutil
from pathlib import Path

from . import Download, EngineError, NeedLogin, Unsupported
from .. import media, paths

FRAGMENTS = 4                 # 分段的影片（YouTube 的 DASH、HLS）同時抓幾段：小一點，不會被網站當成攻擊

NAME = "ytdlp"

_LOGIN_WORDS = ("login", "log in", "sign in", "cookies", "authentication", "private", "rate-limit",
                "members only", "requires a subscription", "not available in your country")
_PART_RE = re.compile(r"^(?P<stem>.+)\.f(?P<fid>[^.]+)\.(?P<ext>\w+)$")


def available():
    try:
        import yt_dlp  # noqa: F401
        from yt_dlp.version import __version__
    except ImportError:
        return False, "沒有安裝 yt-dlp（在 a-Shell 打：pip install yt-dlp）"
    return True, __version__


def format_for(quality="best", audio_only=False, separate=True):
    """yt-dlp 的格式字串。

    照片 app 只吃 H.264（avc1）的 mp4，所以高畫質優先選 avc1 + m4a；
    separate=False（不合成）就只選本身已經有聲音的單一檔。
    """
    if audio_only:
        return "bestaudio[ext=m4a]/bestaudio/best"
    h = "" if str(quality) == "best" else f"[height<={int(quality)}]"
    single = f"best[ext=mp4]{h}/best{h}/best"
    if not separate:
        return single
    return f"bestvideo[ext=mp4][vcodec^=avc1]{h}+bestaudio[ext=m4a]/{single}"


JS_RUNTIME_NOTE = ("YouTube：找不到 JS 執行環境，有些畫質可能拿不到（iPhone 的 a-Shell 裝不了，影片照樣下載；"
                   "電腦可以安裝免費的 deno：https://deno.com）")


class _Logger:
    def __init__(self, log):
        self.log = log
        self.js_warned = False

    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        if "won't be merged" in msg or "ffmpeg" in msg.lower():
            return                        # 預期中的情況（iPhone 上），我們自己合成
        if "javascript runtime" in msg.lower():
            # YouTube 要 JS 執行環境（deno 等）；a-Shell 裝不了。換成一行中文（捷徑模式畫面上不顯示，只記在 log）
            if not self.js_warned:
                self.js_warned = True
                self.log(f"  （提醒）{JS_RUNTIME_NOTE}")
            return
        self.log(f"  （提醒）{msg}")

    def error(self, msg):
        pass                              # 錯誤由 DownloadError 統一處理


def _progress(log):
    state = {"last": -10}

    def hook(d):
        if d.get("status") != "downloading":
            return
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        if not total:
            return
        pct = int(d.get("downloaded_bytes", 0) * 100 / total)
        if pct >= state["last"] + 10:
            state["last"] = pct - pct % 10
            log(f"  下載中 {state['last']}%")
    return hook


def build_options(job, separate=True):
    cfg = job.cfg
    opts = {
        "outtmpl": {"default": str(Path(job.workdir) / "%(uploader,channel,creator|)s %(title).50B [%(id)s].%(ext)s")},
        "format": format_for(cfg.get("quality", "best"), cfg.get("audio_only", False), separate),
        "merge_output_format": "mp4",
        "noplaylist": job.site.key == "youtube",     # 從播放清單分享的影片：只抓這一部
        "playlistend": 50,                           # 圖集 / 合輯最多 50 個
        "windowsfilenames": True,
        "quiet": True,
        "no_warnings": False,
        "noprogress": True,
        "progress_hooks": [_progress(job.log)],
        "logger": _Logger(job.log),
        "socket_timeout": 30,
        "retries": 3,
        "concurrent_fragment_downloads": FRAGMENTS,
        "overwrites": True,
        "updatetime": False,                         # 不要把檔案時間改成上傳時間（日期另外由 Download.date 處理）
        "writethumbnail": False,
        "writeinfojson": False,
    }
    if job.cookiefile:
        opts["cookiefile"] = str(job.cookiefile)
    return opts


def _classify(err):
    text = str(err)
    low = text.lower()
    if "unsupported url" in low:
        return Unsupported("yt-dlp 不支援這個網址")
    if any(w in low for w in _LOGIN_WORDS):
        return NeedLogin(_short(text))
    return EngineError(_short(text))


def _short(text):
    text = re.sub(r"^ERROR:\s*", "", str(text).strip())
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    return text if len(text) <= 300 else text[:300] + "…"


def _format_kinds(info):
    """format_id → "video" / "audio"（從 yt-dlp 回傳的資料判斷分開下載的檔是影像還是聲音）。"""
    kinds = {}
    entries = info.get("entries") if info.get("_type") == "playlist" else [info]
    for entry in entries or []:
        if not entry:
            continue
        for f in entry.get("requested_formats") or []:
            fid = str(f.get("format_id"))
            if f.get("vcodec") not in (None, "none"):
                kinds[fid] = "video"
            elif f.get("acodec") not in (None, "none"):
                kinds[fid] = "audio"
    return kinds


def merge_parts(files, kinds, job):
    """把 xxx.f137.mp4 + xxx.f140.m4a 這種分開的檔用 ffmpeg 合成 xxx.mp4。

    回傳 (合成後的檔案清單, 有沒有合成失敗)。合成成功就刪掉分開的檔。
    """
    groups, out = {}, []
    for f in files:
        m = _PART_RE.match(Path(f).name)
        if m:
            groups.setdefault(m.group("stem"), []).append((m.group("fid"), Path(f)))
        else:
            out.append(Path(f))
    failed = False
    for stem, parts in groups.items():
        video = [p for fid, p in parts if kinds.get(fid) == "video"]
        audio = [p for fid, p in parts if kinds.get(fid) == "audio"]
        if len(video) != 1 or len(audio) != 1:
            out.extend(p for _, p in parts)        # 看不懂的組合：原樣保留
            continue
        target = video[0].with_name(stem + ".mp4")
        code = job.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video[0]), "-i", str(audio[0]),
                        "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-movflags", "+faststart", str(target)])
        if code == 0 and target.is_file() and target.stat().st_size > 0:
            for p in (video[0], audio[0]):
                p.unlink(missing_ok=True)
            out.append(target)
        else:
            target.unlink(missing_ok=True)
            failed = True
    return sorted(out), failed


def _run(job, separate):
    import yt_dlp
    from yt_dlp.utils import DownloadError
    before = set(Path(job.workdir).rglob("*"))
    try:
        with yt_dlp.YoutubeDL(build_options(job, separate)) as ydl:
            info = ydl.extract_info(job.url, download=True) or {}
    except DownloadError as e:
        raise _classify(e) from None
    except Exception as e:                        # yt-dlp 偶爾丟出其他例外：當作一般失敗
        raise EngineError(_short(e)) from None
    files = media.new_files(job.workdir, before)
    return info, files


def has_ffmpeg():
    """能不能合成影像和聲音。

    iPhone（a-Shell）的 ffmpeg 是內建指令，shutil.which 找不到：當作有，合成失敗時照舊改抓單一檔。
    電腦：PATH 裡找得到 ffmpeg 才算有。
    """
    if paths.is_ios():
        return True
    return shutil.which("ffmpeg") is not None


def wants_separate(cfg, ffmpeg=None):
    """要不要分開抓高畫質的影像和聲音（之後合成）。沒有 ffmpeg 就不要：直接抓有聲音的單一檔。"""
    if not cfg.get("merge_hd", True) or cfg.get("audio_only", False):
        return False
    return has_ffmpeg() if ffmpeg is None else bool(ffmpeg)


def download(job):
    ok, why = available()
    if not ok:
        raise EngineError(why)
    separate = wants_separate(job.cfg)
    if not separate and job.cfg.get("merge_hd", True) and not job.cfg.get("audio_only", False):
        job.log("  沒有 ffmpeg：直接抓有聲音的單一檔（畫質可能較低；裝了 ffmpeg 就能抓最高畫質）")
    info, files = _run(job, separate)
    if separate and any(_PART_RE.match(f.name) for f in files):
        files, failed = merge_parts(files, _format_kinds(info), job)
        if failed:
            job.log("  高畫質合成沒成功，改抓單一檔的版本（畫質可能較低）")
            for f in Path(job.workdir).rglob("*"):
                if f.is_file():
                    f.unlink()
            info, files = _run(job, separate=False)
            job.notes.append("高畫質合成失敗，存的是單一檔版本")
    if not files:
        raise EngineError("yt-dlp 沒有下載到任何檔案")
    title = info.get("title") or ""
    from ..postdate import parse_date
    date = parse_date(info.get("timestamp")) or parse_date(info.get("upload_date"))
    return [Download(path=f, title=title, date=date) for f in files]
