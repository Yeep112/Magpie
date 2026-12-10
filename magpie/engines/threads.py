"""Threads（threads.com / threads.net）：gallery-dl、yt-dlp 都不支援，自己讀網頁裡的資料。

Threads 的貼文網頁裡有好幾段 <script type="application/json">，裡面有貼文的資料：
  {"code": "<網址裡的貼文代碼>", "image_versions2": {"candidates": [{"url", "width", "height"}...]},
   "video_versions": [{"url"}...], "carousel_media": [ 每一張也是同樣的格式 ]}
這裡只找「代碼和網址一樣」的那一篇（不會抓到底下的回覆），每一張取最大的圖、有影片就取影片。

只用標準函式庫；只下載資料裡寫的圖片、影片網址，不會照網頁的內容做任何其他事。
"""
import html
import http.cookiejar
import json
import re
import urllib.request
from urllib.parse import urlsplit

from . import Download, EngineError, Unsupported
from .ogmeta import AGENTS, MAX_ITEMS, fetch_file
from .. import media

NAME = "threads"
_SCRIPT = re.compile(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', re.S | re.I)


def available():
    return True, "內建"


def post_code(url):
    """https://www.threads.com/@user/post/DguKzJok0eg?xmt=… → DguKzJok0eg（/t/<代碼> 也可以）。"""
    m = re.search(r"/(?:post|t)/([A-Za-z0-9_-]+)", urlsplit(url).path)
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


def _best_image(item):
    cands = ((item.get("image_versions2") or {}).get("candidates") or [])
    cands = [c for c in cands if isinstance(c, dict) and c.get("url")]
    if not cands:
        return ""
    return max(cands, key=lambda c: (c.get("width") or 0) * (c.get("height") or 0))["url"]


def _media_of(item):
    """一張（或一段影片）的網址：有影片就取影片，不然取最大的圖。"""
    videos = [v for v in (item.get("video_versions") or []) if isinstance(v, dict) and v.get("url")]
    if videos:
        return videos[0]["url"], "video"
    url = _best_image(item)
    return (url, "image") if url else ("", "")


def find_media(page_html, code):
    """網頁 → [(網址, "video"/"image")]，只看代碼一樣的那一篇貼文。找不到回傳 []。"""
    for raw in _SCRIPT.findall(page_html or ""):
        if code not in raw:
            continue
        try:
            data = json.loads(html.unescape(raw) if raw.lstrip().startswith("&") else raw)
        except ValueError:
            continue
        for d in _walk(data):
            if d.get("code") != code:
                continue
            items = d.get("carousel_media") or [d]
            out = []
            for it in items:
                if isinstance(it, dict):
                    url, kind = _media_of(it)
                    if url and (url, kind) not in out:
                        out.append((url, kind))
            if out:
                return out[:MAX_ITEMS * 2]
    return []


def _opener(cookiefile):
    handlers = []
    if cookiefile:
        jar = http.cookiejar.MozillaCookieJar()
        try:
            jar.load(str(cookiefile), ignore_discard=True, ignore_expires=True)
            handlers.append(urllib.request.HTTPCookieProcessor(jar))
        except (OSError, http.cookiejar.LoadError):
            pass
    return urllib.request.build_opener(*handlers)


def fetch_page(url, cookiefile=None, opener=None):
    opener = opener or _opener(cookiefile)
    req = urllib.request.Request(url, headers={"User-Agent": AGENTS[-1], "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8"})
    with opener.open(req, timeout=30) as r:
        raw = r.read(8 * 1024 * 1024)
        return raw.decode(r.headers.get_content_charset() or "utf-8", errors="replace")


def download(job, fetch=None, get_file=None):
    code = post_code(job.url)
    if not code:
        raise Unsupported("不是 Threads 的貼文網址（要有 /post/ 或 /t/）")
    fetch = fetch or (lambda u: fetch_page(u, job.cookiefile))
    get_file = get_file or (lambda u, stem: fetch_file(u, AGENTS[-1], job.workdir, stem))
    try:
        page = fetch(job.url)
    except Exception as e:
        raise EngineError(f"打不開這篇貼文（{e}）")
    items = find_media(page, code)
    if not items:
        raise Unsupported("網頁裡找不到這篇貼文的圖片或影片（可能要登入：放 threads 的 cookies）")
    out = []
    for i, (url, _kind) in enumerate(items, 1):
        try:
            f = get_file(url, f"threads_{code}_{i}")
        except EngineError:
            raise
        except Exception as e:
            job.log(f"  第 {i} 個檔案下載失敗：{e}")
            continue
        if media.is_media(f):
            out.append(Download(path=f, title=code))
        else:
            f.unlink()
    if not out:
        raise EngineError("這篇貼文的檔案都下載失敗")
    return out
