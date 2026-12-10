"""下載完傳 Telegram 通知（可選）：用你自己的 bot（例如 @yeep_assistant_bot）傳訊息給你。

設定一次就好（在 a-Shell 或電腦的命令列打，不要把 token 貼到任何聊天裡）：
  python run.py telegram <你的 bot token>
會自動找到你的聊天 ID（先在 Telegram 對 bot 傳任意一句話），然後傳一則測試訊息。
token 只存在這台裝置的 config.json，不會進 GitHub。關掉：python run.py config telegram_token=
沒網路時不傳（下載結果一樣記在「最近下載」）。
"""
import json
import urllib.parse
import urllib.request

API = "https://api.telegram.org/bot{token}/{method}"


def enabled(cfg):
    return bool(str(cfg.get("telegram_token") or "").strip() and str(cfg.get("telegram_chat_id") or "").strip())


def _call(token, method, params=None, timeout=15, opener=None):
    url = API.format(token=token, method=method)
    data = urllib.parse.urlencode(params or {}).encode("utf-8")
    if opener is not None:
        return opener(url, data)
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "Magpie"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def summary(results):
    ok = [r for r in results if r.status == "ok"]
    lines = [f"🐦‍⬛ Magpie：{len(ok)}/{len(results)} 個完成"]
    for r in results[:10]:
        icon = {"ok": "✓", "queued": "◷", "need_login": "🔒", "duplicate": "↺"}.get(r.status, "✗")
        n = len(r.files)
        lines.append(f"{icon} {r.site} {r.url}" + (f"（{n} 個檔案）" if n else ""))
    return "\n".join(lines)


def send(cfg, text, opener=None):
    """傳訊息。成功回傳 True；沒設定、沒網路、失敗都回傳 False，不會讓下載失敗。"""
    if not enabled(cfg):
        return False
    try:
        res = _call(cfg["telegram_token"], "sendMessage",
                    {"chat_id": cfg["telegram_chat_id"], "text": text[:4000], "disable_web_page_preview": "true"},
                    opener=opener)
        return bool(res.get("ok"))
    except Exception:
        return False


def find_chat_id(token, opener=None):
    """從 bot 收到的最近訊息找出你的聊天 ID；找不到回傳 None。"""
    res = _call(token, "getUpdates", {"limit": "20"}, opener=opener)
    for upd in reversed(res.get("result") or []):
        msg = upd.get("message") or upd.get("channel_post") or {}
        chat = msg.get("chat") or {}
        if "id" in chat:
            return str(chat["id"])
    return None


REMIND_EVERY = 3 * 86400          # 同一個網站的 cookies 提醒，最多三天傳一次


def remind_cookies(cfg, now=None, sender=None):
    """cookies 快過期（7 天內）、過期、或沒有登入資訊時，用 Telegram 提醒（最多三天一次）。回傳傳了哪些提醒。
    只看 cookies 的名稱和到期時間，不傳 cookies 內容。"""
    import time as _time
    from . import jsonfile, paths, sites
    from .engines import cookie_file_for, cookie_warning
    if not enabled(cfg):
        return []
    now = _time.time() if now is None else now
    state_file = paths.home() / "cookie_reminder.json"
    state = jsonfile.read(state_file, {})
    state = state if isinstance(state, dict) else {}
    lines = []
    for site in sites.SITES:
        f = cookie_file_for(site, cfg)
        if not f:
            continue
        warn = cookie_warning(f, site, now)
        if warn and now - float(state.get(site.key, 0) or 0) >= REMIND_EVERY:
            lines.append(warn)
            state[site.key] = now
    if lines:
        from . import cookiehelp
        lines = lines + ["", "重新匯出："] + cookiehelp.steps()
    if lines and (sender or send)(cfg, "🐦‍⬛ Magpie 提醒\n" + "\n".join(lines)):
        jsonfile.write(state_file, state)
        return [ln for ln in lines if ln.startswith("⚠")]
    return []
