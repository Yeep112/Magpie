"""去哪裡拿 cookies：匯出工具、各網站登入頁、教學的連結。

連結都是寫死在程式裡的，不會依照任何網站或伺服器的回應改變。只用標準函式庫。
"""
EXPORT_TOOL = "Get cookies.txt LOCALLY"
EXPORT_CHROME = "https://chromewebstore.google.com/detail/cclelndahbckbenkjhflpdbgdldlbecc"   # Chrome、Edge 都能裝
EXPORT_FIREFOX = "https://addons.mozilla.org/firefox/addon/get-cookies-txt-locally/"
GUIDE = "https://github.com/Yeep112/Magpie#需要登入的網站cookies"          # README 的「需要登入的網站（cookies）」

LOGIN_PAGES = {
    "instagram": "https://www.instagram.com/",
    "threads": "https://www.threads.com/",
    "weverse": "https://weverse.io/",
    "facebook": "https://www.facebook.com/",
    "x": "https://x.com/",
    "tiktok": "https://www.tiktok.com/",
    "pinterest": "https://www.pinterest.com/",
    "youtube": "https://www.youtube.com/",
}

FOLDER_PHONE = "「檔案」app › 我的 iPhone › a-Shell › Magpie › cookies"


def login_page(site_key):
    return LOGIN_PAGES.get(site_key, "")


def steps(site_key=None, label=None, folder=FOLDER_PHONE):
    """拿 cookies 的步驟（每行一步，附連結）。site_key 給了就寫那個網站的登入頁。"""
    page = login_page(site_key) if site_key else ""
    name = label or "該網站"
    return [
        f"1. 電腦的 Chrome / Edge 安裝免費擴充功能 {EXPORT_TOOL}：{EXPORT_CHROME}",
        f"   （Firefox：{EXPORT_FIREFOX}）",
        f"2. 登入 {name}" + (f"（{page}）" if page else "") + "，點擴充功能 → Export，檔名不用改",
        f"3. 傳到 iPhone（AirDrop、iCloud 雲碟），放進 {folder}",
        f"教學：{GUIDE}",
    ]


def short_line():
    """通知裡的一行：去哪裡看怎麼拿 cookies。"""
    return f"→ 怎麼拿 cookies：{GUIDE}"
