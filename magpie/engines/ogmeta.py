"""最後的備案：讀網頁裡給「連結預覽」用的圖片 / 影片（og:image、og:video）。

只用 Python 內建的東西，沒裝 yt-dlp、gallery-dl 也能用；但通常只拿得到第一張圖或預覽影片。
"""
import html.parser
import mimetypes
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from . import Download, EngineError, Unsupported
from .. import media

NAME = "ogmeta"

# 很多網站只給「連結預覽機器人」看完整的 og 標籤，所以先用這個身分，不行再用 iPhone Safari
AGENTS = (
    "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
)
_KEYS_VIDEO = ("og:video:secure_url", "og:video:url", "og:video", "twitter:player:stream")
_KEYS_IMAGE = ("og:image:secure_url", "og:image:url", "og:image", "twitter:image", "twitter:image:src")
MAX_BYTES = 500 * 1024 * 1024
MAX_ITEMS = 10


def available():
    return True, "內建"


class _MetaParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = []                     # [(key, content)]，保留順序（同一個 key 可能有好幾個：圖集）

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return
        a = {k.lower(): (v or "") for k, v in attrs}
        key = (a.get("property") or a.get("name") or "").strip().lower()
        content = a.get("content", "").strip()
        if key and content:
            self.meta.append((key, content))


def parse_media_urls(page_html, base_url):
    """網頁 → 影片網址在前、圖片在後，去掉重複。"""
    p = _MetaParser()
    try:
        p.feed(page_html)
    except Exception:
        pass
    videos = [urljoin(base_url, c) for k, c in p.meta if k in _KEYS_VIDEO]
    images = [urljoin(base_url, c) for k, c in p.meta if k in _KEYS_IMAGE]
    out = []
    for u in videos + images:
        if u.startswith(("http://", "https://")) and u not in out:
            out.append(u)
    return out[:MAX_ITEMS]


def _open(url, agent, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": agent, "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8"})
    return urllib.request.urlopen(req, timeout=timeout)


def fetch_text(url, agent):
    with _open(url, agent) as r:
        raw = r.read(5 * 1024 * 1024)
        charset = r.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace"), r.geturl()


def fetch_file(url, agent, folder, stem):
    with _open(url, agent, timeout=60) as r:
        ctype = (r.headers.get_content_type() or "").lower()
        ext = mimetypes.guess_extension(ctype) or Path(urlsplit(r.geturl()).path).suffix or ".bin"
        if ext == ".jpe":
            ext = ".jpg"
        target = media.unique_path(folder, f"{stem}{ext}")
        size = 0
        with open(target, "wb") as f:
            while True:
                chunk = r.read(256 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_BYTES:
                    f.close()
                    target.unlink(missing_ok=True)
                    raise EngineError("檔案太大（超過 500 MB）")
                f.write(chunk)
    return target


def download(job):
    urls, last_err = [], None
    for agent in AGENTS:
        try:
            page, final = fetch_text(job.url, agent)
        except Exception as e:
            last_err = e
            continue
        urls = parse_media_urls(page, final)
        if urls:
            break
    if not urls:
        if last_err is not None:
            raise EngineError(f"打不開這個網頁（{last_err}）")
        raise Unsupported("網頁裡沒有可以下載的預覽圖或影片")
    out = []
    for i, u in enumerate(urls, 1):
        try:
            f = fetch_file(u, AGENTS[-1], job.workdir, f"{job.site.key}_preview_{i}")
        except EngineError:
            raise
        except Exception as e:
            job.log(f"  第 {i} 個檔案下載失敗：{e}")
            continue
        if media.is_media(f):
            out.append(Download(path=f, note="網頁預覽"))
        else:
            f.unlink(missing_ok=True)
    if not out:
        raise EngineError("網頁預覽的檔案都下載失敗")
    job.notes.append("只抓到網頁預覽（可能不是原始畫質，或只有第一張）")
    return out
