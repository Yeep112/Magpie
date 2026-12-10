"""Weverse 的貼文（weverse.io/<社群>/artist/<貼文ID>、/fanpost/…）：gallery-dl 沒有 Weverse，yt-dlp 只支援直播和影片。

Weverse 的資料要登入，而且每個請求都要帶簽名。yt-dlp 的 Weverse 下載器（WeverseBaseIE）已經會：
從 cookies 拿登入（we2_access_token）、幫請求簽名（_call_api）。這裡借用它去讀貼文資料，
再下載貼文裡的照片（attachment.photo）。yt-dlp 更新時，簽名方式也會跟著更新。

只下載貼文資料裡寫的照片網址；不會照網站的回應做其他事。yt-dlp 只能在這個函式裡 import（沒裝時給中文提示）。
"""
import re
from urllib.parse import urlsplit

from . import Download, EngineError, NeedLogin, Unsupported
from .ogmeta import AGENTS, MAX_ITEMS, fetch_file
from .. import media

NAME = "weverse"


def available():
    try:
        from yt_dlp.extractor import gen_extractor_classes
    except ImportError:
        return False, "要先裝 yt-dlp（在 a-Shell 打：pip install yt-dlp）"
    if not any(c.ie_key() == "Weverse" for c in gen_extractor_classes()):
        return False, "這個版本的 yt-dlp 沒有 Weverse（請更新：python run.py update）"
    return True, "借用 yt-dlp 的 Weverse 登入和簽名"


def post_id(url):
    """https://weverse.io/hearts2hearts/artist/4-244650612?hl=zh-tw → 4-244650612。"""
    m = re.search(r"/(?:artist|fanpost|post|moment/[^/]+/post)/([0-9]+-[0-9]+)", urlsplit(url).path)
    return m.group(1) if m else ""


def _walk(obj):
    stack = [obj]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            yield cur
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)


def find_photos(post):
    """貼文資料 → 照片網址（照貼文裡的順序，不重複）。看 attachment.photo（dict 或 list），其他地方的 photo 也收。"""
    out = []

    def add(item):
        if isinstance(item, dict):
            url = item.get("url") or item.get("originalUrl")
            if isinstance(url, str) and url.startswith("https://") and url not in out:
                out.append(url)

    for d in _walk(post):
        photos = d.get("photo") if isinstance(d, dict) else None
        if isinstance(photos, dict):
            for item in photos.values():
                add(item)
        elif isinstance(photos, list):
            for item in photos:
                add(item)
    return out[:MAX_ITEMS * 2]


def count_videos(post):
    n = 0
    for d in _walk(post):
        v = d.get("video") if isinstance(d, dict) else None
        if isinstance(v, dict):
            n += len(v)
        elif isinstance(v, list):
            n += len(v)
    return n


def post_date(post):
    for key in ("publishedAt", "createdAt"):
        v = post.get(key) if isinstance(post, dict) else None
        if isinstance(v, (int, float)) and v > 0:
            return v / 1000 if v > 1e11 else float(v)          # Weverse 用毫秒
    return 0


def _call_api_with_ytdlp(job, path, vid):
    if not job.cookiefile:                     # 沒有 cookies 就不用試了（Weverse 的貼文都要登入）
        raise NeedLogin("Weverse 要登入：在電腦登入 weverse.io，匯出 cookies 放進 Magpie/cookies")
    import yt_dlp
    from yt_dlp.utils import ExtractorError
    opts = {"quiet": True, "no_warnings": True, "noprogress": True}
    if job.cookiefile:
        opts["cookiefile"] = str(job.cookiefile)
    with yt_dlp.YoutubeDL(opts) as ydl:
        ie = ydl.get_info_extractor("Weverse")
        try:
            ie.initialize()                    # 從 cookies 讀登入（we2_access_token）
            return ie._call_api(path, vid)
        except ExtractorError as e:
            text = str(e)
            if "401" in text or "403" in text:
                raise NeedLogin("Weverse 的 cookies 可能過期了：重新匯出") from None
            raise EngineError(f"讀不到這篇貼文（{text[:150]}）") from None


def download(job, call_api=None, get_file=None):
    pid = post_id(job.url)
    if not pid:
        raise Unsupported("不是 Weverse 的貼文網址（直播、影片交給 yt-dlp）")
    ok, why = available() if call_api is None else (True, "")
    if not ok:
        raise EngineError(why)
    call_api = call_api or (lambda path, vid: _call_api_with_ytdlp(job, path, vid))
    get_file = get_file or (lambda u, stem: fetch_file(u, AGENTS[-1], job.workdir, stem))
    post = call_api(f"/post/v1.0/post-{pid}?fieldSet=postV1", pid)
    if not isinstance(post, dict):
        raise EngineError("Weverse 傳回來的資料看不懂")
    urls = find_photos(post)
    n_video = count_videos(post)
    if not urls:
        if n_video:
            raise Unsupported(f"這篇只有影片（{n_video} 個）：Weverse 貼文裡的影片還不支援")
        raise Unsupported("這篇貼文裡沒有照片")
    date = post_date(post)
    out = []
    for i, url in enumerate(urls, 1):
        try:
            f = get_file(url, f"weverse_{pid}_{i}")
        except EngineError:
            raise
        except Exception as e:
            job.log(f"  第 {i} 張下載失敗：{e}")
            continue
        if media.is_media(f):
            out.append(Download(path=f, title=pid, date=date))
        else:
            f.unlink()
    if not out:
        raise EngineError("這篇貼文的照片都下載失敗")
    if n_video:
        job.notes.append(f"這篇還有 {n_video} 個影片沒有下載（Weverse 貼文裡的影片還不支援）")
    return out
