"""最近下載紀錄（history.json）：每次下載的時間、網站、結果、檔案。最多留 300 筆，舊的自動丟掉。

沒網路時記進離線佇列的連結也會留一筆（狀態 queued），之後補下載成功會再多一筆 ok。
"""
import time
from pathlib import Path

from . import jsonfile, paths

MAX_ITEMS = 300
STATUS_TEXT = {"ok": "✓ 完成", "queued": "◷ 等網路", "need_login": "🔒 要登入", "failed": "✗ 失敗",
               "duplicate": "↺ 下載過了"}


def history_file():
    return paths.home() / "history.json"


def load():
    data = jsonfile.read(history_file(), [])
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []


def file_hash(path):
    """檔案內容的指紋（sha1）；讀不到回傳空字串。"""
    import hashlib
    h = hashlib.sha1()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
    except OSError:
        return ""
    return h.hexdigest()


def known_hashes():
    """之前成功下載過的檔案指紋（不管是哪個連結來的）。"""
    out = set()
    for it in load():
        if it.get("status") == "ok":
            out.update(x for x in (it.get("hashes") or []) if isinstance(x, str) and x)
    return out


def add(results):
    """把這次的下載結果（core.Result 清單）加到最前面。"""
    items = load()
    now = time.strftime("%Y-%m-%d %H:%M")
    new = []
    for r in results:
        if r.status == "duplicate":
            continue
        new.append({
            "time": now,
            "url": r.url,
            "site": r.site,
            "status": r.status,
            "files": list(r.files),
            "hashes": [x for x in (file_hash(f) for f in r.files) if x] if r.status == "ok" else [],
            "message": (r.message or "").splitlines()[0][:200] if r.message else "",
        })
    items = list(reversed(new)) + items
    jsonfile.write(history_file(), items[:MAX_ITEMS])
    from . import yeepstatus
    yeepstatus.write()                    # Yeep Hub 卡片上的「最近下載」


def find_ok(url):
    """這個連結（同一篇，不管追蹤參數）之前成功下載過的紀錄；沒有回傳 None。"""
    from .sites import canonical
    key = canonical(url)
    for it in load():
        if it.get("status") == "ok" and it.get("files") and canonical(it.get("url", "")) == key:
            return it
    return None


DUP_WINDOW = 180                  # 秒：被說「下載過了」之後這麼久內再分享一次，就真的重新下載


def _dup_file():
    return paths.home() / "duplicate_state.json"


def duplicate_of(url, now=None):
    """要不要因為「之前下載過」而跳過：回傳之前那筆紀錄（要跳過）或 None（要下載）。
    剛被跳過、DUP_WINDOW 秒內又分享同一個連結 → 使用者是真的要再存一次，這次就下載。"""
    from .sites import canonical
    now = time.time() if now is None else now
    hit = find_ok(url)
    if not hit:
        return None
    key = canonical(url)
    state = jsonfile.read(_dup_file(), {})
    state = {k: v for k, v in state.items() if isinstance(v, (int, float)) and now - v < DUP_WINDOW} \
        if isinstance(state, dict) else {}
    if key in state:
        state.pop(key)
        jsonfile.write(_dup_file(), state)
        return None
    state[key] = now
    jsonfile.write(_dup_file(), state)
    return hit


def recent(n=20):
    return load()[:n]


def describe(item):
    files = item.get("files") or []
    names = "、".join(Path(f).name for f in files[:3]) + ("…" if len(files) > 3 else "")
    status = STATUS_TEXT.get(item.get("status"), item.get("status", ""))
    return f"{item.get('time', '')}  {status}  {item.get('site', '')}  {names or item.get('url', '')}"


def clear():
    jsonfile.write(history_file(), [])
