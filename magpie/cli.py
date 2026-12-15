"""命令列。在 a-Shell 裡（APP = ~/Documents/Magpie/app）：

  python $APP/run.py <網址或分享文字>    下載
  python $APP/run.py done                「Magpie Save」捷徑存完照片後清空待存區
  python $APP/run.py queue [run|clear]   看 / 補下載 / 清掉離線時記下的連結
  python $APP/run.py config [名稱=值]    看 / 改設定
  python $APP/run.py history [筆數]      最近下載紀錄
  python $APP/run.py clean               清掉暫存（下載被中斷留下的）
  python $APP/run.py telegram <token>    下載完傳 Telegram 通知（off = 關掉）
  python $APP/run.py doctor              檢查環境（套件、ffmpeg、網路、cookies）
  python $APP/run.py cookies [網站]      怎麼拿登入用的 cookies（匯出工具、登入頁的連結）
  python $APP/run.py inspect <網址>      Threads 抓不到時：印出網頁摘要給開發者看
  python $APP/run.py update              更新 Magpie 和下載引擎
  python $APP/run.py setup               第一次安裝（install.py 會自動跑）
  python $APP/run.py version

電腦版：雙擊 Magpie.bat（Windows）/ Magpie.command（Mac）；或 python run.py gui
  python run.py desktop                  重新建立桌面和開始選單的 Magpie 圖示（Windows）
"""
import argparse
import os
import shlex
import shutil
import sys
import time
from pathlib import Path

from . import __version__, config, cookiehelp, core, history, media, network, notify, paths, queue, sites, updater
from . import shortcut as ios_shortcut
from .legal import DISCLAIMER

HELP = __doc__


def _out(msg=""):
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:                         # 舊的 Windows 主控台（cp950）印不出 emoji、韓文時
        enc = sys.stdout.encoding or "utf-8"
        print(str(msg).encode(enc, errors="replace").decode(enc), flush=True)


def _open_url(url):
    """iPhone 上打開網址（例如叫出捷徑）；電腦上不做事。"""
    if paths.is_ios():
        os.system("open " + shlex.quote(url))
        return True
    return False


# 捷徑模式在 a-Shell 畫面上不顯示的訊息（還是會完整記在 logs/shortcut.log）
_QUIET_HIDE = ("（提醒）", "用 ", "展開短網址", "· ")             # 比對去掉開頭空白後的文字


class ShortcutLog:
    """捷徑模式的輸出：a-Shell 畫面只顯示簡短進度（跳過去時看起來乾淨），每一行都完整寫進 logs/shortcut.log
    （只留最近一次，不會越來越大）。"""

    def __init__(self, show=None, path=None):
        self.show = show or _out
        self.path = path or (paths.logs_dir() / "shortcut.log")
        self._f = None
        try:
            self._f = open(self.path, "w", encoding="utf-8")
            self._f.write(time.strftime("%Y-%m-%d %H:%M:%S") + f" Magpie v{__version__}\n")
        except OSError:
            self._f = None

    def __call__(self, msg=""):
        msg = str(msg)
        if self._f:
            try:
                self._f.write(msg + "\n")
                self._f.flush()
            except OSError:
                pass
        if not msg.lstrip().startswith(_QUIET_HIDE):
            self.show(msg)

    def close(self):
        if self._f:
            self._f.close()
            self._f = None


def cmd_grab(texts, shortcut=False, is_online=None, engines=None, log=None, out=None, cfg=None,
             shortcut_version=None):
    """下載。shortcut=True（從 iPhone 捷徑來）時，不管成功、失敗或出錯，最後一定跳回捷徑，捷徑才不會卡在「等待返回」。"""
    version = ios_shortcut.version_of(shortcut, shortcut_version) if (shortcut or shortcut_version) else 0
    quiet = None
    if version and out is None and log is None:
        quiet = ShortcutLog()
        out = log = quiet
        _out("Magpie 下載中…完成後會自動回到捷徑（詳細紀錄：Magpie/logs/shortcut.log）")
    out = out or _out
    try:
        return _cmd_grab(texts, version, is_online, engines, log, out, cfg)
    finally:
        if quiet:
            quiet.close()


def _cmd_grab(texts, version, is_online, engines, log, out, cfg):
    stashed = 0
    if version:
        ios_shortcut.clear_notice()                     # 舊的結果不要被捷徑當成這次的
        stashed = core.stash_inbox()                    # 上次沒存的不要混進這次
        if stashed:
            out(f"上次沒存進照片的 {stashed} 個檔案移到 Magpie/downloads/{core.LEFTOVER_DIR}")
    try:
        return _grab(texts, version, is_online, engines, log or out, out, cfg, stashed)
    except Exception as e:
        if version:
            ios_shortcut.write_notice(f"✗ Magpie 出錯：{type(e).__name__}: {str(e)[:150]}")
        raise
    finally:
        if version:
            ios_shortcut.remind_if_old(version, out)
            _open_url("shortcuts://")                # 回到捷徑，讓它接著把檔案存進照片
            _update_after_return(cfg, is_online, out)   # 自動更新放在回到捷徑之後，不拖慢存照片


def _update_after_return(cfg, is_online, out):
    """回到捷徑之後，a-Shell 在背景檢查 Magpie 有沒有新版（一天一次、不跑 pip）。
    更新好了記下來，下次的通知再說；被 iOS 中途停掉也沒關係（新版先解到旁邊才換，下次再試）。"""
    try:
        cfg = cfg if cfg is not None else config.load()
        msg = updater.maybe_auto_update(cfg, is_online or network.online, log=lambda *_: None, engines=False)
        if msg:
            out(f"⇪ {msg}")
            updater.remember_update(msg)
    except Exception as e:                            # 更新出錯不能影響這次下載
        out(f"（提醒）背景檢查更新失敗：{type(e).__name__}: {e}")


def _not_media(url):
    """不是要下載的網址：捷徑的 iCloud 連結（剪貼簿裡常常有，以前會被當成「其他網站」存一張預覽圖）。"""
    low = url.lower()
    return "icloud.com/shortcuts/" in low


def _update_from_shortcut(version, out):
    """直接按 Magpie 捷徑（沒有分享任何網址）：更新 Magpie 和下載引擎，回傳給捷徑通知的幾行字（呼叫前已確認有網路）。"""
    out("沒有分享網址：檢查 Magpie 和下載引擎有沒有新版…")
    updated, msg = updater.update_app(log=out)
    out(msg)
    engines_ok = updater.maybe_upgrade_engines(log=out)    # pip 比較久：一週一次（下載失敗時會另外馬上更新）
    updater.mark_checked()
    lines = [("⇪ " if updated else "✓ ") + msg.splitlines()[0].rstrip("：:"),
             updater.engine_status_line(engines_ok),
             ios_shortcut.shortcut_status_line(version)]     # 讀硬碟上的新版程式：剛更新也知道捷徑要不要重新加入
    for line in lines[2:]:
        out(line)
    return lines


def _grab(texts, version, is_online, engines, log, out, cfg, stashed=0):
    is_online = is_online or network.online
    cfg = cfg if cfg is not None else config.load()
    urls = []
    for t in texts:
        urls.extend(u for u in sites.extract_urls(t) if u not in urls and not _not_media(u))
    update_lines = None
    if not urls:
        if not version:
            out("沒有找到網址。用法：python run.py <網址>（說明：python run.py help）")
            return 2
        # 直接按捷徑（沒有分享網址）＝ 收更新，再補下載離線時記下的連結；上次沒存到的放回來一起存
        restored, left = core.restore_leftovers()
        restore_lines = []
        if restored:
            stashed = 0                                    # 剛移走的也放回來了，不用再說「上次沒存」
            restore_lines.append(f"↩ 上次沒存進照片的 {restored} 個放回來，這次一起存（不要的取消勾選）"
                                 + (f"；還有 {left} 個，再按一次捷徑" if left else ""))
            out(restore_lines[0])
        waiting = len(queue.due())
        if not is_online():
            msg = "◷ 沒有網路，沒辦法更新"
            if waiting:
                msg += f"\n◷ 還有 {waiting} 個離線時記下的連結，有網路時再按一次捷徑就會補下載"
            elif not restored:
                msg += "（要下載的話：在 app 裡按「分享」→ Magpie）"
            out(msg)
            ios_shortcut.write_notice("\n".join(restore_lines + [msg]))
            return 0
        update_lines = _update_from_shortcut(version, out) + restore_lines
        if not waiting:
            tail = [] if restored else ["要下載：在 app 裡按「分享」→ Magpie"]
            ios_shortcut.write_notice("\n".join(update_lines + tail))
            return 0

    core.cleanup_tmp()                                     # 上次被中斷留下的暫存（超過 1 小時的）
    online = is_online()
    already_queued = {it["url"] for it in queue.load()}
    if online:
        backlog = [u for u in queue.due() if u not in urls]
        if backlog:
            out(f"先補下載離線時記下的 {len(backlog)} 個連結")
        work = backlog + urls
    else:
        backlog, work = [], urls

    results = []
    known = history.known_hashes() if cfg.get("skip_duplicates", True) else set()
    forced = set()
    if cfg.get("skip_duplicates", True):
        fresh = []
        for url in work:
            hit = history.duplicate_of(url) if url in urls else None
            if not hit and url in urls and history.find_ok(url):
                forced.add(url)                           # 3 分鐘內再分享：使用者真的要再存一次
            if hit:
                site = sites.detect(url)
                msg = (f"之前下載過了（{hit.get('time', '')}），這次沒有再存；"
                       f"{history.DUP_WINDOW // 60} 分鐘內再分享一次就會重新下載")
                out(f"[↺] {site.label}：{url}\n  ↺ {msg}")
                results.append(core.Result(url=url, site=site.key, status="duplicate", message=msg))
            else:
                fresh.append(url)
        work = fresh
    for i, url in enumerate(work, 1):
        site = sites.detect(url)
        out(f"[{i}/{len(work)}] {site.label}：{url}")
        res = core.grab(url, cfg, engines=engines, is_online=lambda: online, log=log)
        if res.status == "failed" and online and engines is None and updater.failure_upgrade_allowed():
            # 下載失敗：網站常常改版，先更新下載引擎再試一次（一天最多一次；測試用假引擎時不會跑）
            out("  ✗ 下載失敗，先更新下載引擎（yt-dlp、gallery-dl）再試一次…")
            updater.mark_failure_upgrade()
            if updater.upgrade_engines(log=out):
                res = core.grab(url, cfg, engines=None, is_online=lambda: online, log=log)
                if res.ok:
                    res.notes.append("ℹ 更新下載引擎後重試成功")
        if res.ok and cfg.get("skip_duplicates", True) and url not in forced:
            _drop_same_files(res, known, out)
        if res.ok or res.status == "duplicate":
            queue.mark(url, True)                            # 成功：從離線佇列拿掉（如果在裡面）
        elif url in already_queued:
            queue.mark(url, False, res.message[:200])       # 補下載又失敗：記一次，失敗太多次就不再自動重試
        icon = {"ok": "✓", "queued": "◷", "need_login": "🔒", "duplicate": "↺"}.get(res.status, "✗")
        out(f"  {icon} {res.message}")
        for n in res.notes:
            out(f"    · {n}")
        results.append(res)

    core.write_last_run(results)
    history.add(results)
    if online and notify.enabled(cfg) and results:
        notify.send(cfg, notify.summary(results))
    if online and notify.enabled(cfg):
        notify.remind_cookies(cfg)                        # cookies 快過期：提前用 Telegram 提醒
    if online and not version:                        # 捷徑模式：回到捷徑之後才檢查（_update_after_return）
        msg = updater.maybe_auto_update(cfg, is_online)
        if msg:
            out(f"⇪ {msg}")

    n_inbox = len([p for p in paths.inbox().iterdir() if media.is_media(p)])
    if n_inbox:
        out(f"→ {n_inbox} 個檔案在 Magpie/inbox，等捷徑存進照片")
    by_post = bool(cfg.get("post_date", False))
    if version and update_lines is not None:
        # 直接按捷徑：更新結果 + 補下載的結果（捷徑新版的提醒已經在 update_lines，summarize 不再重複）
        done = ios_shortcut.summarize(results, n_inbox, 0, stashed=stashed, post_date=by_post)
        ios_shortcut.write_notice("\n".join(update_lines + [f"↻ 補下載離線時記下的 {len(backlog)} 個連結：", done]))
    elif version:
        text = ios_shortcut.summarize(results, n_inbox, version, stashed=stashed, post_date=by_post)
        note = updater.pop_update_note()               # 上次回到捷徑之後在背景更新的
        if note:
            text += f"\n⇪ Magpie {note.replace('已更新到', '已自動更新到')}"
        ios_shortcut.write_notice(text)
    failed = [r for r in results if r.status in ("failed", "need_login") and r.url in urls]
    return 1 if failed else 0


SAME_DIR = "重複的檔案"


def _drop_same_files(res, known, out):
    """內容跟之前下載過的一模一樣的檔案（換了連結、別人轉貼的同一張圖）：不再存進照片，移到 downloads/重複的檔案。"""
    if not known:
        return
    keep, moved = [], 0
    inbox = paths.inbox()
    for f in res.files:
        p = Path(f)
        if p.parent == inbox and history.file_hash(p) in known:
            dest = paths.downloads() / SAME_DIR
            dest.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(media.unique_path(dest, p.name)))
            moved += 1
        else:
            keep.append(f)
    if moved:
        res.files = keep
        res.to_photos = max(0, res.to_photos - moved)
        res.notes.append(f"ℹ {moved} 個檔案跟之前下載過的一模一樣，沒有再存（放在檔案 app 的 Magpie/downloads/{SAME_DIR}）")
        if not keep:
            res.status = "duplicate"
            res.message = "內容跟之前下載過的一模一樣，這次沒有再存；3 分鐘內再分享一次就會重新下載"
        out(f"  ↺ {moved} 個檔案之前下載過了（內容一樣），沒有再存")


def cmd_done():
    n = core.finish_inbox()
    _out(f"待存區清空了（{n} 個）")
    return 0


def cmd_queue(action, is_online=None, engines=None):
    items = queue.load()
    if action == "clear":
        queue.clear()
        _out(f"清掉 {len(items)} 個連結")
        return 0
    if action == "run":
        urls = queue.due()
        if not urls:
            _out("沒有要補下載的連結")
            return 0
        return cmd_grab(urls, is_online=is_online, engines=engines)
    if not items:
        _out("離線佇列是空的")
        return 0
    _out(f"離線時記下的連結（{len(items)} 個）：")
    for it in items:
        tries = int(it.get("tries", 0))
        extra = f"，試過 {tries} 次：{it.get('last_error', '')[:80]}" if tries else ""
        _out(f"  • {it['url']}（{it.get('added', '')}{extra}）")
    _out("有網路時下載任何東西都會順便補下載；也可以打：python run.py queue run")
    return 0


def cmd_config(assignments):
    cfg = config.load()
    if assignments:
        try:
            cfg = config.set_values(cfg, assignments)
        except ValueError as e:
            _out(f"✗ {e}")
            return 2
        config.save(cfg)
        _out("已儲存。")
    _out(f"設定（{paths.config_file()}）：")
    _out(config.describe(cfg))
    return 0


def cmd_doctor(check_network=True):
    from .engines import cookie_file_for, load_engines
    cfg = config.load()
    _out(f"Magpie v{__version__}   Python {sys.version.split()[0]}   {'iPhone / iPad（a-Shell）' if paths.is_ios() else sys.platform}")
    _out(f"資料夾：{paths.home()}")
    if sys.version_info < (3, 10):
        _out("  ⚠ Python 版本太舊：最新的 yt-dlp 需要 Python 3.10 以上，3.9 只能停在 2025 年 10 月的版本，"
             "網站改版後可能抓不到。請更新 a-Shell（或電腦的 Python）。")
    for name, engine in load_engines().items():
        ok, info = engine.available()
        _out(f"  {'✓' if ok else '✗'} {name}：{info}")
    if paths.is_ios():
        code = os.system("ffmpeg -version > /dev/null 2>&1")        # a-Shell 內建的 ffmpeg；不要把版本資訊印滿畫面
    else:
        code = 0 if shutil.which("ffmpeg") else 127
    _out(f"  {'✓' if code == 0 else '·'} ffmpeg：{'可以合成高畫質影片' if code == 0 else '沒有（高畫質影片會改抓單一檔）'}")
    if check_network:
        _out(f"  {'✓' if network.online() else '✗'} 網路")
    found = [s.label for s in sites.SITES if cookie_file_for(s, cfg)]
    _out(f"  登入 cookies：{'、'.join(found) if found else '沒有（Instagram、Weverse 可能需要）'}")
    from .engines import cookie_site_key
    labels = {s.key: s.label for s in sites.SITES}
    any_bad = False
    for f in sorted(paths.cookies_dir().iterdir()):
        if not f.is_file() or f.name.startswith("."):
            continue
        key = cookie_site_key(f.name)
        if f.name == "cookies.txt":
            _out(f"    · {f.name}：所有網站共用")
        elif key:
            from .engines import cookie_status
            state, exp = cookie_status(f, key)
            when = time.strftime("%Y-%m-%d", time.localtime(exp)) if exp else ""
            text = {"ok": f"登入有效到 {when}", "soon": f"{when} 就過期，記得重新匯出",
                    "expired": f"{when} 已經過期，請重新匯出", "no_login": "裡面沒有登入資訊（匯出時可能沒登入）",
                    "unknown": ""}[state]
            any_bad = any_bad or state not in ("ok", "unknown")
            _out(f"    {'✓' if state in ('ok', 'unknown') else '⚠'} {f.name} → {labels[key]}" + (f"（{text}）" if text else ""))
        else:
            any_bad = True
            _out(f"    ✗ {f.name}：認不出是哪個網站的（檔名要有網站名稱，例如 instagram、weverse），也要是 .txt")
    if not found or any_bad:
        _out(f"    {cookiehelp.short_line()}（或打：python run.py cookies）")
    _out(f"  離線佇列：{len(queue.load())} 個；待存照片：{len([p for p in paths.inbox().iterdir() if media.is_media(p)])} 個")
    for line in shortcut_check_lines():
        _out(line)
    return 0


STUCK_AFTER = 10 * 60                 # inbox 的檔案放超過 10 分鐘：捷徑應該早就拿走了
LEFTOVER_RECENT = 14 * 24 * 3600      # doctor 看最近兩週


def shortcut_check_lines(now=None):
    """doctor：捷徑有沒有把 inbox 的檔案拿走（只看時間和個數，不印檔名）。都正常回傳一行 ✓。"""
    now = time.time() if now is None else now
    lines = []
    stuck = [p for p in paths.inbox().iterdir() if p.is_file() and media.is_media(p)
             and now - p.stat().st_mtime > STUCK_AFTER]
    recent = [e for e in core.leftover_log() if now - float(e.get("time", 0) or 0) < LEFTOVER_RECENT]
    if not stuck and not recent:
        return ["  捷徑：✓ 最近兩週下載的檔案都有被捷徑拿走"]
    if stuck:
        lines.append(f"  捷徑：⚠ inbox 裡有 {len(stuck)} 個檔案放了超過 10 分鐘，捷徑沒有拿走")
    if recent:
        last = recent[-1]
        when = time.strftime("%m-%d %H:%M", time.localtime(float(last.get("time", 0) or 0)))
        lines.append(f"  捷徑：⚠ 最近兩週有 {len(recent)} 次下載完捷徑沒把檔案拿走（最近一次 {when}，{last.get('count', 0)} 個）")
    lines += [
        "    可能是在選擇清單按了取消，或捷徑設定有問題。檢查捷徑（見 docs/捷徑設定.md 第 3 版）：",
        "    · 「Get file from」的資料夾選 a-Shell、路徑 Magpie/inbox，Error If Not Found 要關",
        "    · If there's no input 選 Continue；存到照片那一步有沒有出現紅字錯誤",
        f"    · 沒存到的在「檔案」app › a-Shell › Magpie › downloads › {core.LEFTOVER_DIR}；直接按一次捷徑會放回來一起存",
    ]
    return lines


def cmd_cookies(rest):
    """印出怎麼拿 cookies：匯出工具、網站登入頁、教學的連結（連結寫死在程式裡）。"""
    site = None
    for t in rest:
        key = t.strip().lower()
        site = next((s for s in sites.SITES if s.key == key or key in s.label.lower()
                     or any(key == d.split(".")[0] for d in s.domains)), None)
        if site is None:
            for u in sites.extract_urls(t):
                site = sites.detect(u)
    folder = cookiehelp.FOLDER_PHONE if paths.is_ios() or not rest else str(paths.cookies_dir())
    _out("登入用的 cookies 要在電腦匯出（手機的 Safari 拿不到 Instagram、Threads 的登入 cookie）：")
    for line in cookiehelp.steps(site.key if site else None, site.label if site else None,
                                 folder=cookiehelp.FOLDER_PHONE if paths.is_ios() else folder):
        _out("  " + line)
    if not site:
        _out("各網站的登入頁：")
        for s in sites.SITES:
            page = cookiehelp.login_page(s.key)
            if page:
                _out(f"  · {s.label}：{page}")
    _out("放好之後打 python run.py doctor 檢查；cookies 等於登入狀態，不要傳給別人。")
    return 0


def cmd_inspect(rest):
    """抓 Threads 貼文的網頁，只印摘要（找不到圖片時給開發者看網頁長怎樣）；完整網頁存在 logs/page.html，不會上傳。"""
    from .engines import cookie_file_for, threads
    urls = [u for t in rest for u in sites.extract_urls(t)]
    if not urls:
        _out("用法：python run.py inspect <Threads 貼文網址>")
        return 2
    url = urls[0]
    code = threads.post_code(url)
    cfg = config.load()
    site = sites.detect(url)
    cookie, borrowed = cookie_file_for(site, cfg), False
    if not cookie:
        cookie = threads.instagram_cookie_file(cfg)
        borrowed = bool(cookie)
    _out(f"貼文代碼：{code or '（找不到）'}")
    tries = []
    if cookie:
        tries.append(("Instagram 的 cookies（借用）" if borrowed else "threads 的 cookies", cookie, borrowed))
    tries.append(("不帶 cookies", None, False))
    page = None
    for label, ck, bor in tries:
        _out(f"── {label}")
        try:
            text, final = threads.fetch_page(url, ck, borrowed=bor, with_url=True)
        except Exception as e:
            _out(f"  ✗ 打不開：{e}")
            continue
        for line in threads.summarize_page(text, code, final):
            _out("  " + line)
        page = page or text
    _out("── 嵌入版（不用登入）")
    try:
        emb = threads.fetch_page(threads.embed_url(url))
        for line in threads.summarize_embed(emb):
            _out("  " + line)
        (paths.logs_dir() / "embed.html").write_text(emb, encoding="utf-8")
    except Exception as e:
        _out(f"  ✗ 打不開：{e}")
    if page is None:
        return 1
    path = paths.logs_dir() / "page.html"
    path.write_text(page, encoding="utf-8")
    _out(f"完整網頁存在 Magpie/logs/page.html（只在這台手機上；可能含你的帳號名稱，不要隨便分享）")
    return 0


def cmd_clean():
    """清掉所有暫存：下載暫存資料夾、壞掉的設定檔備份。不動下載好的檔案和待存照片（那個用 done）。"""
    n_tmp = core.cleanup_tmp(max_age=0)
    n_left = core.cleanup_leftovers()
    _out(f"清掉暫存：下載暫存 {n_tmp} 個、壞掉的備份檔 {n_left} 個")
    n_inbox = len([p for p in paths.inbox().iterdir() if media.is_media(p)])
    if n_inbox:
        _out(f"（待存照片還有 {n_inbox} 個沒動；確定已經存進照片了，再打 python run.py done 清掉）")
    return 0


def cmd_history(n=20):
    items = history.recent(n)
    if not items:
        _out("還沒有下載紀錄")
        return 0
    _out(f"最近 {len(items)} 筆下載：")
    for it in items:
        _out("  " + history.describe(it))
    return 0


def cmd_telegram(args, opener=None):
    """python run.py telegram <token>：設定 Telegram 通知。python run.py telegram off：關掉。"""
    cfg = config.load()
    if not args:
        _out("用法：python run.py telegram <bot token>　（先在 Telegram 對你的 bot 傳一句話）")
        _out("關掉：python run.py telegram off")
        _out(f"目前：{'已開啟' if notify.enabled(cfg) else '沒有開啟'}")
        return 0
    if args[0] in ("off", "關"):
        config.save(config.set_values(cfg, ["telegram_token=", "telegram_chat_id="]))
        _out("已關閉 Telegram 通知")
        return 0
    token = args[0].strip()
    try:
        chat = notify.find_chat_id(token, opener=opener)
    except Exception as e:
        _out(f"✗ 連不上 Telegram（{type(e).__name__}）：確認 token 正確、而且有網路")
        return 1
    if not chat:
        _out("✗ 找不到聊天：請先在 Telegram 打開你的 bot、傳任意一句話，再執行一次")
        return 1
    cfg = config.set_values(cfg, [f"telegram_token={token}", f"telegram_chat_id={chat}"])
    config.save(cfg)
    ok = notify.send(cfg, "🐦‍⬛ Magpie 通知已開啟：之後下載完會傳到這裡", opener=opener)
    _out("✓ Telegram 通知已開啟，已傳一則測試訊息" if ok else "⚠ 設定存好了，但測試訊息沒傳出去")
    return 0


def cmd_update(engines_too=True):
    updated, msg = updater.update_app(log=_out)
    _out(msg)
    if engines_too:
        ok = updater.upgrade_engines(log=_out)
        _out("下載引擎已更新" if ok else "下載引擎更新失敗（可以在 a-Shell 打：pip install --upgrade yt-dlp gallery-dl）")
    updater.mark_checked()
    return 0


def cmd_setup():
    for fn in (paths.inbox, paths.downloads, paths.cookies_dir, paths.logs_dir):
        fn()
    if not paths.config_file().exists():
        config.save(config.load())
    from .engines import load_engines
    missing = [n for n, e in load_engines().items() if not e.available()[0]]
    if missing:
        updater.upgrade_engines(log=_out)
    app, inbox = paths.app_dir(), paths.home() / "inbox"
    if paths.is_ios() and not os.environ.get("MAGPIE_HOME"):
        # 印短的寫法：a-Shell 的完整路徑（/private/var/mobile/Containers/…）重裝 a-Shell 後會變
        app, inbox = "~/Documents/Magpie/app", "~/Documents/Magpie/inbox"
    _out("")
    _out(DISCLAIMER)
    _out("")
    _out("安裝好了。")
    _out(f"還沒加入「Magpie」捷徑的話，打開這頁按裡面的捷徑連結：{ios_shortcut.UPDATE_PAGE}")
    _out("自己做捷徑：步驟和要填的指令在 docs/捷徑設定.md。")
    _out(f"（資料夾：程式 {app}，等存進照片的檔案 {inbox}）")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="magpie", add_help=False)
    p.add_argument("args", nargs="*")
    p.add_argument("--shortcut", action="store_true", help="從捷徑呼叫：下載完回到捷徑（第 1 版捷徑）")
    p.add_argument("--shortcut-version", type=int, default=0, help="捷徑的版本（第 2 版起），舊的會提醒更新")
    p.add_argument("--no-engines", action="store_true", help="update 時不更新 yt-dlp / gallery-dl")
    p.add_argument("-h", "--help", action="store_true")
    return p


def main(argv=None):
    ns, unknown = build_parser().parse_known_args(sys.argv[1:] if argv is None else argv)
    args = ns.args
    if ns.help or not args or args[0] in ("help", "說明"):
        _out(HELP)
        _out(DISCLAIMER)
        return 0
    cmd, rest = args[0], args[1:]
    if cmd == "version":
        _out(f"Magpie v{__version__}")
        return 0
    if cmd == "done":
        return cmd_done()
    if cmd == "queue":
        return cmd_queue(rest[0] if rest else "list")
    if cmd == "config":
        return cmd_config(rest)
    if cmd == "inspect":
        return cmd_inspect(rest)
    if cmd == "cookies":
        return cmd_cookies(rest)
    if cmd == "doctor":
        return cmd_doctor(check_network="--offline" not in unknown)
    if cmd == "update":
        return cmd_update(engines_too=not ns.no_engines)
    if cmd == "clean":
        return cmd_clean()
    if cmd == "history":
        return cmd_history(int(rest[0]) if rest and rest[0].isdigit() else 20)
    if cmd == "telegram":
        return cmd_telegram(rest)
    if cmd == "setup":
        return cmd_setup()
    if cmd == "gui":
        try:
            import tkinter  # noqa: F401
        except ImportError:
            _out("✗ 這個 Python 沒有 tkinter（視窗元件）。請用 python.org 或 Anaconda 的 Python。")
            return 1
        from . import gui
        if "--selftest" in unknown:
            shot = next((u.split("=", 1)[1] for u in unknown if u.startswith("--screenshot=")), None)
            return gui.selftest(screenshot=shot, out=_out)
        return gui.main(flags=unknown)
    if cmd == "launch":
        from . import desktop
        return desktop.launch(out=_out)
    if cmd == "desktop":
        from . import desktop
        return 0 if desktop.create_shortcuts(out=_out) else 1
    return cmd_grab(args, shortcut=ns.shortcut, shortcut_version=ns.shortcut_version)
