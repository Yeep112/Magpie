"""離線佇列：沒網路時先把連結記下來，下次有網路時自動補下載。

queue.json：[{"url": ..., "added": "2026-12-10 08:30", "tries": 0, "last_error": ""}, ...]
"""
import time

from . import jsonfile, paths

MAX_TRIES = 5          # 失敗這麼多次就不再自動重試（還留在清單裡，可以手動重試或清掉）


def _now():
    return time.strftime("%Y-%m-%d %H:%M")


def load(path=None):
    data = jsonfile.read(path or paths.queue_file(), [])
    return [x for x in data if isinstance(x, dict) and x.get("url")] if isinstance(data, list) else []


def save(items, path=None):
    jsonfile.write(path or paths.queue_file(), items)
    if path is None:
        from . import yeepstatus
        yeepstatus.write()                # Yeep Hub 卡片上的「離線佇列」


def add(url, path=None, error=""):
    items = load(path)
    for it in items:
        if it["url"] == url:
            if error:
                it["last_error"] = error
            save(items, path)
            return False
    items.append({"url": url, "added": _now(), "tries": 0, "last_error": error})
    save(items, path)
    return True


def due(path=None):
    """該自動重試的連結。"""
    return [it["url"] for it in load(path) if int(it.get("tries", 0)) < MAX_TRIES]


def mark(url, ok, error="", path=None):
    items = load(path)
    if ok:
        items = [it for it in items if it["url"] != url]
    else:
        for it in items:
            if it["url"] == url:
                it["tries"] = int(it.get("tries", 0)) + 1
                it["last_error"] = error
    save(items, path)


def clear(path=None):
    save([], path)
