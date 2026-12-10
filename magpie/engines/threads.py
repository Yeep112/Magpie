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
    """走遍 JSON 裡所有的 dict。Threads 常把一段 JSON 再包成字串放在另一段 JSON 裡（"{\\"code\\":…}"），
    這種字串裡有貼文資料的也拆開來看。"""
    stack = [obj]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            yield cur
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
        elif isinstance(cur, str) and len(cur) > 20 and cur[:1] in "{[" and \
                ("image_versions2" in cur or "video_versions" in cur or '"code"' in cur):
            try:
                stack.append(json.loads(cur))
            except ValueError:
                pass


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


def _blocks(page_html, code):
    for raw in _SCRIPT.findall(page_html or ""):
        if code not in raw:
            continue
        try:
            yield json.loads(html.unescape(raw) if raw.lstrip().startswith("&") else raw)
        except ValueError:
            continue


def _collect(post):
    items = post.get("carousel_media") or [post]
    out = []
    for it in items:
        if isinstance(it, dict):
            url, kind = _media_of(it)
            if url and (url, kind) not in out:
                out.append((url, kind))
    return out


def find_media(page_html, code):
    """網頁 → [(網址, "video"/"image")]，只看代碼一樣的那一篇貼文。找不到回傳 []。
    1) 有 code 而且有圖片資料的那個 dict；2) 有 code 的 dict 沒有圖片時，用它的 pk / id 找同一篇的圖片資料。"""
    ids = set()
    for data in _blocks(page_html, code):
        for d in _walk(data):
            if d.get("code") != code:
                continue
            out = _collect(d)
            if out:
                return out[:MAX_ITEMS * 2]
            for k in ("pk", "id"):
                if d.get(k):
                    ids.add(str(d[k]))
    if ids:
        for data in _blocks(page_html, code):
            for d in _walk(data):
                if (str(d.get("pk", "")) in ids or str(d.get("id", "")) in ids) and \
                        (d.get("image_versions2") or d.get("video_versions") or d.get("carousel_media")):
                    out = _collect(d)
                    if out:
                        return out[:MAX_ITEMS * 2]
    return []


_TAG = re.compile(r"<(img|video|source)\b([^>]*)>", re.I)
_CDN = ("cdninstagram.com", "fbcdn.net")
_SKIP = ("s150x150", "s64x64", "s100x100", "profile_pic", "/t51.2885-19/", "/t51.82787-19/",   # 大頭貼
         "static.cdninstagram.com", "/rsrc.php/")                                              # 網站圖示


def embed_url(url):
    """貼文的嵌入版網頁（給其他網站嵌入用的，不用登入，圖片直接寫在網頁裡）。"""
    parts = urlsplit(url)
    return f"https://{parts.netloc}{parts.path.rstrip('/')}/embed"


def _attr(attrs, name):
    m = re.search(r'\b' + name + r'\s*=\s*"([^"]*)"', attrs, re.I) or \
        re.search(r"\b" + name + r"\s*=\s*'([^']*)'", attrs, re.I)
    return html.unescape(m.group(1)) if m else ""


def find_embed_media(page_html):
    """嵌入版網頁 → [(網址, "video"/"image")]：<video>/<source> 的影片、<img> 的圖（srcset 取最大），不要大頭貼。"""
    out, seen = [], set()
    for tag, attrs in _TAG.findall(page_html or ""):
        tag = tag.lower()
        src = _attr(attrs, "src")
        if tag == "img":
            srcset = _attr(attrs, "srcset")
            if srcset:
                best = max((c.strip().rsplit(" ", 1) for c in srcset.split(",") if c.strip()),
                           key=lambda p: float(re.sub(r"[^0-9.]", "", p[1]) or 0) if len(p) == 2 else 0)
                src = best[0] or src
        if not src.startswith("https://") or not any(c in src for c in _CDN) or any(s in src for s in _SKIP):
            continue
        key = urlsplit(src).path
        if key in seen:
            continue
        seen.add(key)
        out.append((src, "video" if tag in ("video", "source") or ".mp4" in key else "image"))
    return out[:MAX_ITEMS * 2]


def find_taken_at(page_html, code):
    """貼文發布的時間（taken_at，Unix 時間）；找不到回傳 0。"""
    for raw in _SCRIPT.findall(page_html or ""):
        if code not in raw or "taken_at" not in raw:
            continue
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        for d in _walk(data):
            if d.get("code") == code and isinstance(d.get("taken_at"), (int, float)):
                return float(d["taken_at"])
    return 0


def find_embed_date(page_html):
    """嵌入版網頁裡的發文時間：<time datetime="…">、"taken_at":…、data-utime="…"；找不到回傳 0。"""
    import datetime as _dt
    page_html = page_html or ""
    m = re.search(r'"taken_at"\s*:\s*(\d{9,11})', page_html) or re.search(r'data-utime="(\d{9,11})"', page_html)
    if m:
        return float(m.group(1))
    m = re.search(r'<time[^>]*\bdatetime="(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?'
                  r'(Z|[+-]\d{2}:?\d{2})?"', page_html, re.I)
    if m:
        y, mo, d, h, mi, sec = (int(x) for x in m.groups()[:6])
        tz = m.group(7)
        if tz:
            off = 0 if tz == "Z" else (1 if tz[0] == "+" else -1) * (int(tz[1:3]) * 60 + int(tz[-2:]))
            zone = _dt.timezone(_dt.timedelta(minutes=off))
            return _dt.datetime(y, mo, d, h, mi, sec, tzinfo=zone).timestamp()
        return _dt.datetime(y, mo, d, h, mi, sec).timestamp()
    return 0


def _cookie(name, value, domain, path, secure, expires):
    return http.cookiejar.Cookie(0, name, value, None, False, domain, True, domain.startswith("."), path or "/",
                                 True, secure, expires, False, None, None, {})


def load_jar(cookiefile, as_threads=False):
    """讀 Netscape 格式的 cookies 檔（自己讀：Python 3.9 的 MozillaCookieJar 會漏掉 #HttpOnly_ 開頭的行，
    而 Instagram 的 sessionid 就是那種）。as_threads=True：Instagram 的 cookies 改成送給 threads.com / threads.net
    （Threads 用 Instagram 帳號登入；沒有 threads 的 cookies 時試試看）。讀不了回傳 None。"""
    try:
        lines = open(cookiefile, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return None
    jar = http.cookiejar.CookieJar()
    for line in lines:
        if line.startswith("#HttpOnly_"):
            line = line[len("#HttpOnly_"):]
        elif not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 7:
            continue
        domain, _sub, path, secure, expires, name, value = parts[:7]
        try:
            exp = int(float(expires)) or None
        except ValueError:
            exp = None
        secure = secure.upper() == "TRUE"
        if as_threads:
            if "instagram" not in domain:
                continue
            for dom in (".threads.com", ".threads.net"):
                jar.set_cookie(_cookie(name, value, dom, path, secure, exp))
        else:
            jar.set_cookie(_cookie(name, value, domain, path, secure, exp))
    return jar


def instagram_cookie_file(cfg=None):
    """沒有 threads 的 cookies 時，用 Instagram 的（如果有放）。"""
    from .. import config as _config, sites
    from . import cookie_file_for
    return cookie_file_for(sites.detect("https://www.instagram.com/"), cfg or _config.load())


def _opener(cookiefile, borrowed=False):
    handlers = []
    if cookiefile:
        jar = load_jar(cookiefile, as_threads=borrowed)
        if jar is not None:
            handlers.append(urllib.request.HTTPCookieProcessor(jar))
    return urllib.request.build_opener(*handlers)


def fetch_page(url, cookiefile=None, opener=None, borrowed=False, with_url=False):
    opener = opener or _opener(cookiefile, borrowed)
    req = urllib.request.Request(url, headers={"User-Agent": AGENTS[-1], "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8"})
    with opener.open(req, timeout=30) as r:
        raw = r.read(8 * 1024 * 1024)
        text = raw.decode(r.headers.get_content_charset() or "utf-8", errors="replace")
        return (text, r.geturl()) if with_url else text


def summarize_page(page, code, final_url=""):
    """給 inspect 指令看的摘要：只有數字和有沒有出現某些字，不含 cookies 或網頁內容。"""
    scripts = _SCRIPT.findall(page or "")
    title = re.search(r"<title[^>]*>(.*?)</title>", page or "", re.S | re.I)
    lines = [
        f"網頁大小：{len(page or '')} 字",
        f"最後的網址：{urlsplit(final_url).netloc}{urlsplit(final_url).path}" if final_url else "",
        f"標題：{html.unescape(title.group(1)).strip()[:60]}" if title else "標題：（沒有）",
        f"JSON 區塊：{len(scripts)} 個，其中有貼文代碼的：{sum(1 for s in scripts if code in s)} 個",
        f"網頁裡出現貼文代碼：{(page or '').count(code)} 次",
    ]
    for key in ("image_versions2", "video_versions", "carousel_media", "\"code\"", '\\"code\\"', "login", "og:image"):
        lines.append(f"  {key}：{(page or '').count(key)} 次")
    lines.append(f"找到的檔案：{len(find_media(page, code))} 個")
    return [x for x in lines if x]


def summarize_embed(page):
    tags = _TAG.findall(page or "")
    cdn = [t for t, a in tags if any(c in a for c in _CDN)]
    found = find_embed_media(page)
    return [f"嵌入版網頁大小：{len(page or '')} 字",
            f"  img / video / source 標籤：{len(tags)} 個，其中 Instagram 圖庫的：{len(cdn)} 個",
            f"  找到的檔案：{len(found)} 個（影片 {sum(1 for _, k in found if k == 'video')} 個）",
            f"  發文時間：{_fmt(find_embed_date(page))}"]


def _fmt(ts):
    import time as _t
    return _t.strftime("%Y-%m-%d %H:%M", _t.localtime(ts)) if ts else "（找不到）"


def download(job, fetch=None, get_file=None):
    code = post_code(job.url)
    if not code:
        raise Unsupported("不是 Threads 的貼文網址（要有 /post/ 或 /t/）")
    custom_fetch = fetch is not None                  # 測試會給假的 fetch：嵌入版也用它，不真的連網
    if fetch is None:
        cookie, borrowed = job.cookiefile, False
        if not cookie:
            cookie = instagram_cookie_file(job.cfg)
            borrowed = bool(cookie)
        if borrowed:
            job.log("  （沒有 threads 的 cookies，試試看用 Instagram 的）")

        def fetch(u):
            try:
                return fetch_page(u, cookie, borrowed=borrowed)
            except Exception:
                if not borrowed:
                    raise
                job.log("  （借用 Instagram 的 cookies 打不開，改成不帶 cookies）")
                return fetch_page(u, None)
    get_file = get_file or (lambda u, stem: fetch_file(u, AGENTS[-1], job.workdir, stem))
    try:
        page = fetch(job.url)
    except Exception as e:
        raise EngineError(f"打不開這篇貼文（{e}）")
    items = find_media(page, code)
    taken = find_taken_at(page, code)
    if not items:
        # 沒登入時貼文網頁裡沒有圖片資料：改看嵌入版（不用登入）
        try:
            emb = fetch(embed_url(job.url)) if custom_fetch else fetch_page(embed_url(job.url))
            items = find_embed_media(emb)
            taken = taken or find_embed_date(emb)
        except Exception as e:
            job.log(f"  （嵌入版也打不開：{e}）")
            items = []
        if items:
            job.log(f"  （用嵌入版網頁找到 {len(items)} 個）")
    if not items:
        raise Unsupported("網頁裡找不到這篇貼文的圖片或影片（可能要登入：放 threads.com 的 cookies）")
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
            out.append(Download(path=f, title=code, date=taken))
        else:
            f.unlink()
    if not out:
        raise EngineError("這篇貼文的檔案都下載失敗")
    return out
