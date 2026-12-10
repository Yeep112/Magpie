"""認得哪些網站、每個網站依序用哪些下載方式。

要支援新網站：在 SITES 加一筆（網站代號、名稱、網域、依序嘗試的引擎、需不需要登入的提示）。
引擎：ytdlp（yt-dlp，影片為主）、gallerydl（gallery-dl，照片、圖集為主）、ogmeta（只讀網頁的預覽圖 / 影片，不需要任何套件）。
"""
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit


@dataclass(frozen=True)
class Site:
    key: str
    label: str
    domains: tuple
    engines: tuple
    login_hint: str = ""


SITES = (
    Site("youtube", "YouTube", ("youtube.com", "youtu.be", "youtube-nocookie.com"), ("ytdlp",)),
    Site("instagram", "Instagram", ("instagram.com", "instagr.am"), ("gallerydl", "ytdlp", "ogmeta"),
         "Instagram 多半要登入才抓得到：把 cookies 存成 Magpie/cookies/instagram.txt（見 README「登入」）"),
    Site("facebook", "Facebook", ("facebook.com", "fb.watch", "fb.com", "fb.me"), ("ytdlp", "gallerydl", "ogmeta"),
         "私人或社團的貼文要登入：把 cookies 存成 Magpie/cookies/facebook.txt"),
    Site("threads", "Threads", ("threads.net", "threads.com"), ("threads", "gallerydl", "ytdlp", "ogmeta"),
         "Threads 有些貼文要登入才抓得到：在電腦登入 threads.com，匯出 cookies 放進 Magpie/cookies"),
    Site("weverse", "Weverse", ("weverse.io",), ("weverse", "ytdlp", "gallerydl", "ogmeta"),
         "Weverse 幾乎都要登入：在電腦登入 weverse.io，匯出 cookies 放進 Magpie/cookies（檔名不用改）"),
    Site("pinterest", "Pinterest", ("pinterest.com", "pin.it", "pinimg.com"), ("gallerydl", "ytdlp", "ogmeta")),
    Site("x", "X（Twitter）", ("x.com", "twitter.com"), ("gallerydl", "ytdlp", "ogmeta"),
         "有些貼文要登入：把 cookies 存成 Magpie/cookies/x.txt"),
    Site("tiktok", "TikTok", ("tiktok.com",), ("ytdlp", "gallerydl")),
)

OTHER = Site("other", "其他網站", (), ("ytdlp", "gallerydl", "ogmeta"))

# 國家網域（pinterest.jp、pinterest.co.uk…）也要認得
_PINTEREST_RE = re.compile(r"(^|\.)pinterest\.[a-z.]+$")

# 結尾不能是引號：直的 " '，還有 iPhone「智慧型標點」換成的彎引號 “ ” ‘ ’
_URL_RE = re.compile(r"https?://[^\s<>\"'“”‘’，。、「」]+", re.IGNORECASE)
# 分享文字裡常見沒有 https:// 的短網址（pin.it/xxxx、youtu.be/xxxx）
_BARE_RE = re.compile(r"(?<![\w/.])((?:pin\.it|youtu\.be|fb\.watch)/[\w\-]+)", re.IGNORECASE)


def extract_urls(text):
    """從分享進來的文字找出所有網址（保留順序、去掉重複；結尾的標點去掉）。"""
    if not text:
        return []
    found = []
    for m in _URL_RE.finditer(text):
        found.append(m.group(0).rstrip(").,!?;:]}>」』）”’"))
    for m in _BARE_RE.finditer(text):
        found.append("https://" + m.group(1))
    out = []
    for u in found:
        if u not in out:
            out.append(u)
    return out


def host_of(url):
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def _match(host, domain):
    return host == domain or host.endswith("." + domain)


def detect(url):
    host = host_of(url)
    if not host:
        return OTHER
    for site in SITES:
        if any(_match(host, d) for d in site.domains):
            return site
        if site.key == "pinterest" and _PINTEREST_RE.search(host):
            return site
    return OTHER


# 分享出來的短網址：先展開成完整網址再交給下載引擎（Pinterest app 分享的是 pin.it/xxxx）
SHORT_HOSTS = ("pin.it",)


def is_short(url):
    return host_of(url) in SHORT_HOSTS


def by_key(key):
    for site in SITES:
        if site.key == key:
            return site
    return OTHER


def canonical(url):
    """判斷「同一個連結」用的寫法：去掉追蹤參數（?igsh=、?xmt=…）、www.、結尾的 /；YouTube 只看影片 ID。"""
    p = urlsplit(url)
    host = p.netloc.lower().split("@")[-1].split(":")[0]
    for prefix in ("www.", "m.", "mobile."):
        if host.startswith(prefix):
            host = host[len(prefix):]
    path = p.path.rstrip("/")
    if host == "youtu.be":
        return "youtube/" + path.strip("/").split("/")[0]
    if host.endswith("youtube.com"):
        v = parse_qs(p.query).get("v")
        if v:
            return "youtube/" + v[0]
        m = re.match(r"/(?:shorts|live|embed)/([^/?#]+)", path)
        if m:
            return "youtube/" + m.group(1)
    if host == "threads.net":
        host = "threads.com"
    return host + path
