"""最近下載紀錄（history.json）：每次下載的時間、網站、結果、檔案。最多留 300 筆，舊的自動丟掉。

沒網路時記進離線佇列的連結也會留一筆（狀態 queued），之後補下載成功會再多一筆 ok。
"""
import time
from pathlib import Path

from . import jsonfile, paths

MAX_ITEMS = 300
STATUS_TEXT = {"ok": "✓ 完成", "queued": "◷ 等網路", "need_login": "🔒 要登入", "failed": "✗ 失敗"}


def history_file():
    return paths.home() / "history.json"


def load():
    data = jsonfile.read(history_file(), [])
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []


def add(results):
    """把這次的下載結果（core.Result 清單）加到最前面。"""
    items = load()
    now = time.strftime("%Y-%m-%d %H:%M")
    new = []
    for r in results:
        new.append({
            "time": now,
            "url": r.url,
            "site": r.site,
            "status": r.status,
            "files": list(r.files),
            "message": (r.message or "").splitlines()[0][:200] if r.message else "",
        })
    items = list(reversed(new)) + items
    jsonfile.write(history_file(), items[:MAX_ITEMS])


def recent(n=20):
    return load()[:n]


def describe(item):
    files = item.get("files") or []
    names = "、".join(Path(f).name for f in files[:3]) + ("…" if len(files) > 3 else "")
    status = STATUS_TEXT.get(item.get("status"), item.get("status", ""))
    return f"{item.get('time', '')}  {status}  {item.get('site', '')}  {names or item.get('url', '')}"


def clear():
    jsonfile.write(history_file(), [])
