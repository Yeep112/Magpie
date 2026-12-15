"""給 Yeep Hub 卡片看的即時數據（格式見 YeepHub 的 docs/integration.md）。

電腦版才寫（iPhone 的 a-Shell 沒有 Yeep Hub）：
  Windows  %LOCALAPPDATA%\\Yeep\\status\\magpie.json
  Mac      ~/Library/Application Support/Yeep/status/magpie.json
  其他     ~/.local/share/Yeep/status/magpie.json
環境變數 YEEPHUB_STATUS_DIR 可以改位置。用 MAGPIE_HOME 換了資料夾、又沒設 YEEPHUB_STATUS_DIR 時（測試就是這樣）不寫，
才不會把測試的假資料寫到使用者真的 Yeep Hub。

只放「離線佇列幾個」和「最近一次下載」：不放網址、檔名以外的東西（卡片在別人看得到的螢幕上）。
寫失敗不影響下載（整個包在 try 裡）。
"""
import os
import sys
import time

from . import jsonfile, paths

APP_ID = "magpie"
RUNNING = None          # v0.6.0：電腦版視窗開著時 {"version", "pid"}（Yeep Hub 卡片的「開著」、開著的是舊版時提醒關掉再開）


def mark_running(version):
    """電腦版視窗打開時呼叫一次：之後寫的即時數據都帶 running（pid 關掉以後 Yeep Hub 自己看得出來）。"""
    global RUNNING
    RUNNING = {"version": str(version), "pid": os.getpid()}
    return RUNNING


def status_dir():
    env = os.environ.get("YEEPHUB_STATUS_DIR")
    if env:
        return env
    if os.environ.get("MAGPIE_HOME") or paths.is_ios():
        return None
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "Yeep", "status")
    if sys.platform == "darwin":
        return os.path.join(os.path.expanduser("~"), "Library", "Application Support", "Yeep", "status")
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share"),
                        "Yeep", "status")


def build(queue_items, history_items):
    """回傳要寫的內容（dict）。"""
    from . import history
    n = len(queue_items)
    items = [{"label": "離線佇列", "value": f"{n} 個" if n else "沒有", "tone": "warn" if n else "good"}]
    line = ""
    if history_items:
        it = history_items[0]
        ok = sum(1 for x in history_items[:50] if x.get("status") == "ok")
        items.append({"label": "最近下載", "value": (it.get("time") or "")[5:] or "—"})
        status = history.STATUS_TEXT.get(it.get("status"), it.get("status", ""))
        line = f"最近一次：{it.get('site', '')} {status}（最近 {min(50, len(history_items))} 筆成功 {ok} 筆）".strip()
    if n:
        # 卡片上的按鈕只能打開資料夾、網址（Yeep Hub 的安全規則），所以不做「補下載」按鈕：
        # 按「開啟」打開 Magpie，有網路 3 秒內就會自動補（gui.AUTO_QUEUE_FIRST_MS）
        line = f"離線佇列有 {n} 個：按「開啟」打開 Magpie，有網路就會自動補下載"
    return {"updated": time.strftime("%Y-%m-%dT%H:%M:%S"), "items": items, "line": line[:80]}


def write():
    """更新 magpie.json；不寫（手機、測試）回傳 None，寫好回傳路徑。任何錯誤都吞掉。"""
    try:
        d = status_dir()
        if not d:
            return None
        from . import history, queue
        path = os.path.join(d, APP_ID + ".json")
        data = build(queue.load(), history.recent(50))
        running = RUNNING
        if running is None:                  # 指令列下載（另一個程式）寫的：視窗開著的那個 running 留著，不要蓋掉
            old = jsonfile.read(path, None)
            running = old.get("running") if isinstance(old, dict) else None
        if isinstance(running, dict) and running.get("pid"):
            data["running"] = running
        jsonfile.write(path, data)
        return path
    except Exception:  # noqa: BLE001 — 給卡片看的，壞了也不能影響下載
        return None
