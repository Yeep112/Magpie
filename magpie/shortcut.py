"""iPhone 的「Magpie」捷徑：捷徑版本、給捷徑看的結果（notice.txt）、捷徑裡要填的指令。

捷徑第 3 版：If there's no input 選 Continue（直接按＝更新）、Get File from Folder 的 Error If Not Found 關掉（沒檔案時不報錯）。
捷徑第 2 版起：
- 指令會先看 ~/Documents/Magpie/app/run.py 在不在：在就直接跑（沒網路也能用）；
  不在就從 GitHub 下載 install.py 安裝（只有第一次、而且要有網路），裝好接著下載。
- 指令會帶 --shortcut-version，Magpie 發現捷徑比較舊時提醒使用者重新加入新的捷徑。
- 下載完把一兩行結果寫進 Magpie/notice.txt，捷徑用 a-Shell 在背景 cat 出來、顯示成通知。
- 檔案 2 個以上時，捷徑用「Choose from List」（Select Multiple + Select All Initially）讓使用者取消不要的，其他直接存。
  沒存的（取消勾選、按了取消、存失敗）留在 inbox，下次開始前由 core.stash_inbox() 移到 downloads/未存進照片。

這裡只用標準函式庫，也不會依照網站或伺服器的回應做任何事（連結都是寫死在程式裡的）。
"""
import re
import time
from pathlib import Path

from . import jsonfile, paths

CURRENT_VERSION = 3                     # 捷徑的最新設計（docs/捷徑設定.md）；改了捷徑就加一
LINK_VERSION = 2                        # README「安裝」的 iCloud 連結是第幾版：開發者分享新連結、README 換好之後才改成跟 CURRENT_VERSION 一樣
# 提醒「請重新加入」只看 min(CURRENT_VERSION, LINK_VERSION)：新連結還沒放上 README 之前，不會叫大家去加一個一樣舊的捷徑。
UPDATE_PAGE = "https://github.com/Yeep112/Magpie#安裝"     # README 的「安裝」：放最新的捷徑連結
INSTALL_URL = "https://raw.githubusercontent.com/Yeep112/Magpie/main/install.py"
REMIND_EVERY = 24 * 3600                # 舊捷徑的提醒：一天最多停下來顯示一次
REMIND_SECONDS = 6

# 捷徑「Execute Command」（在 App 裡執行）要填的指令，後面接〔合併的文字〕和一個 "。
# a-Shell 不支援 && 和換行接指令，所以整段放在一個 python -c 裡；引號裡的 ; 是 Python 的，不是 shell 的。
BOOTSTRAP = ("import os;f=__file__=os.path.expanduser('~/Documents/Magpie/app/run.py');"
             "exec(open(f,encoding='utf-8').read() if os.path.exists(f) else "
             "__import__('urllib.request').request.urlopen('" + INSTALL_URL + "').read())")
COMMAND = 'python -c "' + BOOTSTRAP + '" --shortcut --shortcut-version ' + str(CURRENT_VERSION) + ' "'
CLEAN_COMMAND = "rm -f ~/Documents/Magpie/inbox/*"           # 存完照片後（在 Extension 裡執行）
NOTICE_COMMAND = "cat ~/Documents/Magpie/notice.txt"         # 拿結果顯示成通知（在 Extension 裡執行）


def version_of(shortcut_flag, version):
    """捷徑的版本：第 1 版只帶 --shortcut，第 2 版起帶 --shortcut-version N；不是從捷徑來的是 0。"""
    if version:
        return int(version)
    return 1 if shortcut_flag else 0


def required_version():
    """要提醒重新加入的界線：README 上真的拿得到的最新捷徑。"""
    return min(CURRENT_VERSION, LINK_VERSION)


def outdated(version):
    return 0 < version < required_version()


def outdated_text():
    return f"⚠ Magpie 捷徑有新版，請重新加入：{UPDATE_PAGE}"


def latest_version(source=None):
    """硬碟上這個檔案寫的、要提醒重新加入的捷徑版本（CURRENT_VERSION 和 LINK_VERSION 取小的）。
    剛用 update 換成新版程式時，記憶體裡的還是舊的，要讀檔案才知道新的。"""
    try:
        text = Path(source or __file__).read_text(encoding="utf-8")
    except OSError:
        return required_version()
    found = [int(m.group(1)) for m in re.finditer(r"^(?:CURRENT|LINK)_VERSION = (\d+)", text, re.M)]
    return min(found) if found else required_version()


def shortcut_status_line(version, latest=None):
    """通知裡說捷徑本身要不要重新加入（Magpie 程式會自己更新，捷徑不會）。"""
    latest = latest or latest_version()
    if 0 < version < latest:
        return f"⚠ 捷徑有新版（第 {latest} 版，你的是第 {version} 版），請重新加入：{UPDATE_PAGE}"
    return f"✓ 捷徑是最新版（第 {version} 版），不用重新加入"


def notice_file():
    return paths.home() / "notice.txt"


def summarize(results, n_inbox, version=CURRENT_VERSION, no_urls=False, stashed=0, post_date=False):
    """給捷徑通知用的幾行字（不含 token、cookies 等私人資料，只有結果和網站名稱）。"""
    lines = []
    if stashed:                                       # 放最前面：上次的檔案沒存到，使用者要先知道
        lines.append(f"⚠ 上次有 {stashed} 個沒存進照片：在「檔案」app › a-Shell › Magpie › downloads › 未存進照片")
    if no_urls:
        lines.append("✗ 沒有找到網址（請從 app 的「分享」選 Magpie，或先複製連結）")
    ok = [r for r in results if r.status == "ok"]
    queued = [r for r in results if r.status == "queued"]
    dup = [r for r in results if r.status == "duplicate"]
    bad = [r for r in results if r.status not in ("ok", "queued", "duplicate")]
    if n_inbox:
        where = "照貼文時間排在圖庫裡" if post_date else "在圖庫最下面"
        lines.append(f"✓ 存進照片：{n_inbox} 個檔案（{where}）")
    elif ok:
        lines.append(f"✓ 下載好 {len(ok)} 個（放在「檔案」app：a-Shell › Magpie › downloads）")
    for r in ok:
        if r.preview:
            hint = next((n[3:] for n in r.notes if n.startswith("提示：")), "")
            lines.append("⚠ 只抓到網頁預覽圖，不是原檔（可能畫質低、被裁切）" + (f"。{hint}" if hint else ""))
            break
    if dup:
        lines.append(f"↺ 之前下載過了：{len(dup)} 個，這次沒有再存（3 分鐘內再分享一次就會重新下載）")
    if queued:
        lines.append(f"◷ 沒有網路：{len(queued)} 個連結先記下來，有網路時自動補下載")
    if bad:
        icon = "🔒" if bad[0].status == "need_login" else "✗"
        more = f"（另外 {len(bad) - 1} 個也失敗）" if len(bad) > 1 else ""
        lines.append(f"{icon} {bad[0].message[:120]}{more}")
    extra = []
    for r in results:
        for n in r.notes:
            if n.startswith(("⚠", "ℹ")) and n not in extra and not (r.preview and n.startswith("提示")):
                extra.append(n)
    lines.extend(n[:160] for n in extra[:2])
    cookie_trouble = any(r.status == "need_login" or r.preview for r in results) or \
        any("cookies" in n for n in extra[:2])
    if cookie_trouble:
        from . import cookiehelp
        lines.append(cookiehelp.short_line())
    if outdated(version):
        lines.append(outdated_text())
    return "\n".join(lines) or "Magpie 完成"


def write_notice(text):
    path = notice_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")
    return path


def clear_notice():
    try:
        notice_file().unlink()
    except OSError:
        pass


def _state_file():
    return paths.home() / "shortcut_state.json"


def remind_if_old(version, out, sleep=None, now=None):
    """舊捷徑（第 1 版）不會顯示 notice.txt：在 a-Shell 畫面印出提醒、停幾秒讓人看得到（一天最多一次）。"""
    if not outdated(version):
        return False
    sleep = sleep or time.sleep
    now = now or time.time
    state = jsonfile.read(_state_file(), {})
    last = state.get("reminded", 0) if isinstance(state, dict) else 0
    out("")
    out("=" * 32)
    out(outdated_text())
    out("（舊的捷徑還能用，但新的會自動安裝、顯示下載結果）")
    out("=" * 32)
    if now() - float(last or 0) < REMIND_EVERY:
        return False
    jsonfile.write(_state_file(), {"reminded": now()})
    sleep(REMIND_SECONDS)
    return True
