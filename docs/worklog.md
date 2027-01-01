# 開發紀錄

新的寫在最上面。每一筆：版本、日期、改了什麼、改哪些檔案、為什麼、還沒做完的、狀態。

## 進行中

- **`claude/rules` 上等著的（2027-01-01，Yeep Hub 對話，只改規則，跟著下一版一起收）**：使用者 21:21「如果開始跑測試了 新加的任何功能都可以並進下一個版本 不要因此打斷測試 寫進所有軟體的repo中」。`CLAUDE.md`（有整份規則的 `AGENTS.md` 也是）多一節「測試跑起來以後，新加的功能併進下一版」。

- （目前沒有）

## v0.7.0（2026-12-31，Yeep Hub 對話）— 給別人用之前的 20 件事，剩下的五件補完｜狀態：已推 pending

使用者 2026-12-31 13:44「好 把沒有完成的都做完」。`claude/rules`（20 件事的規則、`claim_cleanup.py` 清舊的 `claude/*`）一起合進來。
- `docs/隱私.md`：連到哪裡、送出什麼、怎麼全部刪掉（iPhone、電腦）；電腦版「免責聲明」按鈕改成「聲明、隱私」（`legal.PRIVACY`）。`tests/test_launch.py` 比對程式裡寫的每一個網站。
- README：網站表加整理的月份和「不是即時檢查」；「上千個網站多半可以」沒有根據，改掉。README、`notify.py` 的 bot 範例名稱拿掉（那是使用者自己的）。
- 鍵盤：Enter 也能按按鈕、勾選框、下拉按鈕（`install_enter`）；「最近下載」打開就選好第一筆、Enter 打開資料夾、Esc 關。視窗自我檢查多了 `keyboard_problems`。
- 顏色集中在 `gui.COLORS`，測試量對比。
- 下載、更新、收更新的程式沒有動。

## v0.6.8（2026-12-27，Tallomi 對話）— 共用規則加「測試：通過的不重跑，被打斷只補跑剩下的」（只改規則）｜狀態：已推 pending
- 使用者 2026-12-27 19:36（Tallomi 對話）：「如果之前全部通過 就不用重跑了？」「對於其他軟體也是如此 一起放入repo吧」。`CLAUDE.md` 加一節「測試：通過的不重跑，被打斷只補跑剩下的」（原稿在 Yeep Hub 的 `CLAUDE.md`，用它的 `tools/privacy_rule.py --write` 放）；程式沒有改。
- 同一版再加一節「只改規則，不單獨出一版」（使用者 21:58 從建議清單選的）：以後只改規則放在 `claude/rules` 分支，跟著下一個有功能的版本一起收；隱私、更新的保護這幾種照舊馬上出。這一版還沒收，所以疊在同一版，版本號不變。

## v0.6.7（2026-12-26，Yeep Hub 對話）— 隱私規則加「擁有者和使用者分開」（只改規則）｜狀態：已推 pending
- 使用者 2026-12-26 19:13（Yeep Hub 對話）：分享出去的都是使用者介面、不能從使用者介面回溯擁有者模式，寫進所有 repo。`CLAUDE.md`（有完整規則的 `AGENTS.md` 也是）隱私那一節加「擁有者和使用者分開」；程式沒有改。

## v0.6.6（2026-12-25，Daybook 對話）— 收更新時由現在這一版檢查新版｜狀態：已推 pending（接在 v0.6.5 後面）

使用者 00:50：「我希望所有軟體還有以後的新軟體都可以增加這個 寫進 repo」。原因：軟體和檢查都是 AI 寫的，同一次更新可以兩個一起改。
- `tools/receive.py` `approve`（雲端測試通過之後、checkout 之前）→ `tools/updategate.py`（yeep-core 1.15.0 整份複製）；保護清單 `tools/gate.json`。
- 規則在 `CLAUDE.md`「更新不能自己放寬保護」。測試 `tests/test_updater_receive_repo.py`。下載、手機的部分沒有改。
- 這一版自己是用舊的收更新程式收的，下一版開始才會檢查。

## v0.6.5（2026-12-25，Yeep Hub 對話）— 隱私規則加「規則和詢問不算保障」（只改規則）｜狀態：已推 pending

使用者 00:53 要求：Daybook 的隱私規則多的那一段「規則和詢問不算保障」（使用者 2026-12-24 說的）放進每個軟體。
- `CLAUDE.md`、`AGENTS.md` 那一節多四行（原稿在 Yeep Hub 的 `CLAUDE.md`，用 `tools/privacy_rule.py --write` 放過來）。程式沒有改。這個 repo 還沒有 `docs/隱私.md`，第一次改到資料出口時再建。

## v0.6.4（2026-12-24，Yeep Hub 對話）— 會涉及使用者隱私的改動先問（只改規則）｜狀態：已推 pending

使用者 20:39 要求寫進每個 Yeep 軟體的 repo：「如果有任何對話需要更改任何東西 要涉及我的隱私的時候在那個對話提醒『這樣做會涉及我的隱私』再三跟我確認 除非我同意 不然就是忽略不做」。
- `CLAUDE.md`、`AGENTS.md` 多「會涉及使用者隱私的改動」。原稿在 Yeep Hub 的 `CLAUDE.md`，要改先改那裡，再用 Yeep Hub 的 `tools/privacy_rule.py <資料夾> --write` 放過來。程式沒有改。
- 使用者 20:48 補一條（同一節最後）：修改、優化時自己建測試檔把功能測過，用完刪掉。

## v0.6.3（2026-12-16）— 捷徑第 3 版、doctor 檢查捷徑、直接按捷徑放回未存進照片｜狀態：已推 pending

使用者 00:27 貼回改進清單（3 項全做）。起因：00:09 直接按捷徑更新時「Get file from a-Shell」報 The file doesn't exist（Error If Not Found 沒關）。
- 捷徑第 3 版：`shortcut.CURRENT_VERSION = 3`（`COMMAND` 帶 `--shortcut-version 3`）。新增 `LINK_VERSION = 2`（README「安裝」的 iCloud 連結是第幾版）、
  `required_version()` = 兩個取小的；`outdated()`、`latest_version()`（讀硬碟上兩個值取小的）、通知的「捷徑有新版」都看它。
  **使用者分享第 3 版的 iCloud 連結後**：README「安裝」換連結、第 2 版字樣改第 3 版、`LINK_VERSION = 3`，那一版起第 2 版的人才會被提醒重新加入。
  docs/捷徑設定.md 加「第 3 版改了什麼」（第 2 → 3 版手機上改 3 個地方）；發佈與更新.md、開發者一節寫 LINK_VERSION。
- doctor：`core.stash_inbox()` 每次移走 inbox 剩下的檔案就記一筆 `leftover_log.json`（時間、個數，留 10 筆，不記檔名）；
  `cli.shortcut_check_lines()`：inbox 有放超過 10 分鐘的、或最近兩週有移走紀錄 → ⚠ 加上要檢查的捷徑設定；都沒有 → ✓。
- 直接按捷徑：`core.restore_leftovers(limit=30)` 把 downloads/未存進照片 裡照片收得下的（photo_ok）最新 30 個放回 inbox，
  捷徑照常存（2 個以上會跳選擇清單，沒勾的被捷徑的 rm 刪掉——取消勾選本來就是「不要」）。有放回時通知加「↩ 上次沒存進照片的 N 個放回來…」，
  不再說「上次有 N 個沒存」，也不說「要下載：…」。沒網路也會放回。分享下載時不放回。
- 測試：tests/test_v063.py；test_v051 的 latest_version 測試改看 required_version()。

## v0.6.2（2026-12-15）— 通知說檔案在哪、自動更新放到回到捷徑之後｜狀態：已推 pending

使用者 23:40 貼回上一版的改進清單（4 項全做）。
- 通知：`shortcut.summarize(..., post_date=)` → 「✓ 存進照片：N 個檔案（在圖庫最下面）」，post_date 開的寫「照貼文時間排在圖庫裡」。
  上次沒存到的（`core.stash_inbox`）改成**第一行** 「⚠ 上次有 N 個沒存進照片：在「檔案」app › a-Shell › Magpie › downloads › 未存進照片」。
- YouTube 的「No supported JavaScript runtime」：yt-dlp 支援的 JS 執行環境（deno、node、bun、quickjs）a-Shell 都沒有、也裝不了，所以只換訊息：
  `ytdlp._Logger.warning` 換成一行 `（提醒）JS_RUNTIME_NOTE`（一次下載只說一次）；捷徑模式畫面本來就不顯示「（提醒）」開頭的，只記在 logs/shortcut.log。
  電腦版提示可以裝免費的 deno。
- 自動更新：捷徑模式 `_grab` 不再在最後 `maybe_auto_update`；改在 `_cmd_grab` 的 finally、`_open_url("shortcuts://")` **之後** `_update_after_return()`
  （`maybe_auto_update(..., engines=False)` 不跑 pip，一天一次；出錯吞掉）。更新好了 `updater.remember_update()` 記在 `update_note.json`，
  下次捷徑通知 `pop_update_note()` 加「⇪ Magpie 已自動更新到 vX」。iOS 在背景停掉 a-Shell 也沒關係：`install_zip` 先解到 .new 才換，失敗維持舊版。
  非捷徑（a-Shell 手打、電腦版指令列）照舊在下載完更新。發佈與更新.md、README「怎麼更新」已改。
- 測試：tests/test_v062.py。

## v0.6.1（2026-12-15）— 存進照片的日期用現在｜狀態：已推 pending

- 使用者 23:27：分享 YouTube Shorts，a-Shell 下載成功、自動跳回捷徑、通知「✓ 存進照片」，但照片 app 裡「沒有存檔到」。
  原因（推測，等使用者在照片 app 的「最近儲存」確認）：yt-dlp 預設 `updatetime` 把檔案時間改成**上傳時間**、gallery-dl 的 mtime 後處理改成**貼文時間**，
  影片也可能帶舊的 creation_time，照片 app 就把它排到很久以前。v0.5.0 把 post_date 預設關掉，只關了 Magpie 自己寫日期，引擎改的時間還在。
- `postdate.make_fresh(path, run)`：影片用 ffmpeg -c copy 把 creation_time 改成現在；JPEG 的 EXIF 不動；檔案時間改成現在。不丟例外、失敗留原檔。
- `core.grab`：iPhone、save_to=photos、post_date 關（預設）時，轉檔之後對每個檔案 `make_fresh`。post_date 開的照舊用貼文時間。
- `engines/ytdlp.build_options`：`updatetime: False`（日期另外由 Download.date 處理，post_date 開的時候用）。
- 另外看到 a-Shell 的 yt-dlp 提醒「No supported JavaScript runtime」（YouTube 要 deno 之類的 JS 執行環境，a-Shell 沒有），可能少了一些畫質；還沒處理。
- 測試：tests/test_v061.py。

## v0.6.0（2026-12-15，Yeep Hub 對話）— Yeep Hub 卡片的「開著」｜狀態：已推 pending

使用者 10:49 貼回 Yeep Hub 對話的改進清單第 2 項（Magpie、兩個 launcher 也寫即時數據）。Magpie 的即時數據 v0.5.4 就有了（離線佇列、最近下載），這版只補 running。
- `magpie/yeepstatus.py`：`RUNNING`／`mark_running(version)`；`write` 帶 `running: {version, pid}`（格式見 Yeep Hub `docs/integration.md`）。
  指令列下載（另一個程式，`RUNNING` 是 None）寫的時候把檔案裡原本的 running 留著，不要蓋掉視窗那個（pid 關了 Yeep Hub 自己看得出來）。
- `magpie/gui.py`：開視窗時 `mark_running(__version__)`。Magpie 不收別的軟體的訊息（沒有要帶的資料），apps.json 不寫 accepts。
- 版本號：`magpie/__init__.py`、`release.json`、`Magpie.app` 的 Info.plist。測試 `tests/test_v060.py`。

## v0.5.4 追加（2026-12-15，Yeep Hub 對話）— 用完的 claim 分支由 GitHub Actions 自動刪｜狀態：已推 pending

使用者 00:10「除了 Tallomi 都加上去吧」：Claude 在雲端刪不了分支（代理擋，HTTP 403）。v0.5.4 還沒發佈，所以併進同一版（只加 CI，不改程式）。

- `.github/workflows/claim-cleanup.yml`、`.github/claim_cleanup.py`（各 Yeep repo 同一份）：每次推 pending／發佈到 main 時，從 commit 第一行找出最大的版本號，
  `claim/<版本>` ≤ 它的刪掉，比較大的留著；只碰 `claim/x.y.z`，`claude/*`、main、pending 都不動。`tests/test_claim_cleanup.py`。

## v0.5.4 追加（2026-12-14，Yeep Hub 對話）— 收更新留下最後幾行｜狀態：已推 pending

使用者 22:16 貼回 Yeep Hub 的改進清單第 1 項。v0.5.4 還沒發佈，併進同一版。

- `tools/receivemark.py` 換成 yeep-core 1.5.0 的整份複製（多 `finish(tail=)`、`Capture`、`clean_tail`）。
- `tools/receive.py`：印出來的最後幾行存進 `.git/yeep-receive.json`（Yeep Hub v0.11.0 起在卡片、通知、AI 說原因）。測試 `tests/test_updater_receive_repo.py` 多檢查 `tail`。

## v0.5.4（2026-12-14）— yeep.json、Yeep Hub 卡片的即時數據｜狀態：已推 pending

- 16:44 追加：推 pending 之前的檢查 `tools/prepush.py`（從 yeep-core 1.3.0 整份複製成 `tools/prepush_core.py`）：版本號要比 main 新（收過的版號不再推）、接在最新的 pending 和 main 後面。CLAUDE.md／AGENTS.md 加一條。只給 Claude 推之前用，不影響軟體本身。

- 13:15 追加：yeep-core 1.3.0 receivemark 多一次性標記（Mac 的 Yeep Hub 用 Terminal 開 .command，環境變數傳不過去；`by_now(folder=)` 讀、`start` 用過就刪），重新複製。

- **收更新兩邊互相提醒**（使用者 12:29、12:35）：`tools/receivemark.py`（從 yeep-core 1.3.0 整份複製，Magpie 不用 yeep-core）；
  `tools/receive.py` 包一層（另一邊正在收就不開始、印上次收更新、結束記下誰收了哪一版／沒東西可收不蓋掉）。測試 `ReceiveFlowTest.test_both_sides_record`。
  CLAUDE.md、AGENTS.md 加規則。只有一個 workflow，沒有「另一個 workflow 還在排隊」的問題。

**為什麼**：使用者要每個 Yeep 軟體都放一份 `yeep.json`，並把即時數據寫給 Yeep Hub 的卡片（格式見 YeepHub 的 `docs/integration.md`）。
v0.5.3 還在 pending 沒收，這版接在它後面（release.json 的更新說明把 v0.5.3 的也留著，收更新時一起發佈）。

**做了什麼**
- `yeep.json`（新）：YeepHub 的 `tools/make_yeep_json.py magpie` 產生；id 跟 YeepHub 的 apps.json 一樣，只是「Magpie 裝在這裡」。
  電腦版從 main 的 zip 整包更新，所以裝好的資料夾也會有。
- `magpie/yeepstatus.py`（新）：寫 `%LOCALAPPDATA%\Yeep\status\magpie.json`（Mac、Linux 見檔頭）：離線佇列幾個（有的話 warn）、最近下載的時間、
  一行「最近一次：網站 狀態（最近 N 筆成功 M 筆）」。**不放網址、檔名**（卡片在別人看得到的螢幕上，也不收集任何資料，只寫在這台電腦）。
  手機（a-Shell）不寫；`MAGPIE_HOME` 換過又沒設 `YEEPHUB_STATUS_DIR`（測試就是這樣）也不寫，才不會把測試資料寫到使用者真的 Yeep Hub。
  任何錯誤都吞掉，不影響下載。
- 寫的時機：`queue.save`（預設路徑時）、`history.add`、電腦版視窗打開時（背景執行緒）。
- `Magpie.app/Contents/Info.plist` 版本跟著改；`docs/README.md` 檔案表加兩行。
- 測試：`tests/test_v054.py`（yeep.json 格式和版本號、不寫的情況、佇列和紀錄更新卡片、不放網址、寫失敗不影響）。
- 追加（同一版、還沒收；使用者 11:14 的清單第 7 項）：想要卡片上一顆「補下載離線佇列」的按鈕。**沒做成 `magpie://`**：要寫 Windows 登錄檔註冊網址，
  而且 Yeep Hub 的按鈕規則是只能打開 https、資料夾、文件，不能執行程式（安全規則，不放寬）。改成：`gui.AUTO_QUEUE_FIRST_MS` 打開視窗 3 秒後先看一次離線佇列
  （以前第一次要等 60 秒），卡片 line 寫「離線佇列有 N 個：按「開啟」打開 Magpie，有網路就會自動補下載」。測試 `tests/test_v054.py::QueueOnOpenTest`。
- 追加（使用者 12:03 收 Yeep Hub 遇到「rate limit exceeded」、同意借用已登入的 GitHub 帳號；11:14 清單第 4 項）：`tools/receive.py` 加 `gh_token`（`git credential fill`，和 yeep-core ghauth 一樣的做法；Magpie 不用 yeep-core 所以寫在這裡）、`rate_limited`、`ci_status(opener=)` 借用登入、401 不借用再試、認得 ratelimit；第 2 步 ratelimit → 等到恢復（最多再多 45 分鐘），error 再試 5 次。`tests/__init__.py` 設 `YEEP_NO_GH_TOKEN=1`。測試 4 項。`發佈與更新.md` 加一節。
- 沒推 `claim/v0.5.4`：Claude 的環境刪不了 GitHub 上的分支；同一個對話一次只做一個軟體。舊的 `claim/v0.5.3` 請使用者在 GitHub 的 Branches 頁刪。

## v0.5.3（2026-12-12）— 整合第 1 階段：固定規則、多對話規則、快速改善｜狀態：已推 pending

**為什麼**：使用者在主對話說「開始整合」：所有軟體補上 2026-12-11 的固定規則（輸入框游標放最後、展開／收起整列可點）、
2026-12-12 的多對話更新規則，加上整合規劃文件裡 Magpie 的 ⚡ 快速改善。

**做了什麼**
- 規則：CLAUDE.md「共用的固定規則」加兩條（輸入框游標、展開／收起整列可點），後面加整節「好幾個對話同時更新」；AGENTS.md 加一句指向它；
  worklog 最上面加「## 進行中」。
- 輸入框游標：`gui.install_cursor_end(root)` 用 `bind_class(..., "<FocusIn>", add="+")` 套到 TEntry / Entry / TCombobox / TSpinbox / Spinbox，
  `after_idle` 等 Tk 處理完點擊再 `selection_clear()` + `icursor("end")`。App 建好時呼叫。自我檢查（`cursor_end_problems`）也檢查網址框。
- 展開／收起：Magpie 目前沒有展開／收起的元件（「登入用 cookies ▾」是整顆按鈕的下拉選單，最近下載是表格），只寫進規則，之後新增要照做。
- 沒有 ffmpeg 直接抓單一檔：`ytdlp.has_ffmpeg()`（電腦看 `shutil.which`；iPhone 的 a-Shell ffmpeg 是內建指令，當作有，照舊合成、失敗再抓單一檔）、
  `wants_separate(cfg)`；沒 ffmpeg 時一開始就用 `format_for(separate=False)`，記一行「沒有 ffmpeg：直接抓有聲音的單一檔」。原本每部高畫質影片要下載兩次。
- yt-dlp 加 `concurrent_fragment_downloads = FRAGMENTS`（4）。
- 自動補下載離線佇列（電腦版）：`AUTO_QUEUE_MS` 60 秒一次 `App._auto_queue_tick()` → 佇列有東西、Worker 沒在忙 → `Worker.auto_queue()`
  在背景看網路（`network.online(timeout=1.5)`）；有網路且有這次連線還沒自動試過的連結 → 印「↻ 有網路了：自動補下載…」再 `cmd_grab`。
  沒網路或沒東西做時送 `("idle", 0)`，畫面不多一行；看網路時 `Worker.checking`，狀態列不顯示「下載中」。
  一直失敗的連結同一次連線只自動試一次（`_auto_seen`），斷線再連上才再試，不會每分鐘重試把 `tries` 用完。
- 副標題 `wraplength` 原本寫死 760，視窗最小 720、125% 縮放會被切：改成 `self.subtitle` 跟著標題列的 `<Configure>` 寬度
  （`subtitle_wrap(寬度, 圖示 + 邊界)`），`layout_problems` 多檢查 subtitle，自我檢查多檢查換行寬度不超過視窗。
- 開視窗前不 import yt-dlp：`desktop.engines_missing()` 改用 `importlib.util.find_spec`（只看裝了沒），`invalidate_caches()` 讓剛 pip 裝好的也找得到。
  原本 App 建立時 `__import__("yt_dlp")` 要多等一兩秒。
- README（常見問題 ffmpeg、電腦版自動補下載）、release.json 更新說明、版本號 0.5.3（`magpie/__init__.py`、release.json、Info.plist）。
- 測試：tests/test_v053.py（不連網；GUI 的游標測試需要螢幕，雲端 Windows / Mac 會跑，Linux 由 `gui --selftest` 檢查）。

**改到的檔案**：CLAUDE.md、AGENTS.md、README.md、docs/worklog.md、release.json、Magpie.app/Contents/Info.plist、magpie/__init__.py、
magpie/gui.py、magpie/desktop.py、magpie/engines/ytdlp.py、tests/test_v053.py

**還沒做完**
- 中型工作這次不做：設定視窗選下載資料夾、真的進度條（目前只在記錄裡印「下載中 N%」）。
- 自動補下載只在電腦版視窗開著時；手機（a-Shell）沒有常駐程式，維持「下次下載／直接按捷徑時補」。

## v0.5.2（2026-12-10）— 加上「去哪裡拿 cookies」的連結｜狀態：已推 pending

- 使用者問手機能不能匯出 cookies：Safari 擴充功能看不到 HttpOnly cookie（Instagram / Threads 的 sessionid 是），所以要用電腦匯出。
  使用者要「軟體加上網址連結，讓我找得到 cookie」。
- `magpie/cookiehelp.py`（新）：寫死的連結 —— Get cookies.txt LOCALLY（Chrome 線上應用程式商店 ID cclelndahbckbenkjhflpdbgdldlbecc、Firefox）、
  README「需要登入的網站（cookies）」錨點 `#需要登入的網站cookies`（測試會檢查標題還在）、各網站登入頁；`steps()`、`short_line()`。
- 用在：
  - `run.py cookies [網站或網址]`（新指令，HELP 也加了）。
  - `doctor`：沒有 cookies 或有過期 / 沒登入資訊 / 認不出的檔案時，多印教學連結。
  - 捷徑通知（`shortcut.summarize`）：need_login、只抓到預覽圖、或附註提到 cookies 時加一行「→ 怎麼拿 cookies：<教學>」。
  - Telegram cookies 提醒（`notify.remind_cookies`）：附完整步驟和連結（Telegram 的連結可以直接點）；回傳值仍只有 ⚠ 那幾行。
  - 電腦版：「登入用 cookies 資料夾」按鈕改成 ttk.Menubutton「登入用 cookies ▾」，選單項目由 `gui.cookie_menu_items()` 產生
    （打開資料夾、安裝匯出工具、看教學、各網站登入頁；`webbrowser.open`）。排版要看雲端截圖。
  - `cookie_warning` 的「沒有登入資訊」加上「或是用手機匯出的」。
- 測試：tests/test_v052.py。

## v0.5.1（2026-12-10）— 直接按捷徑補下載離線佇列、通知說捷徑要不要重新加入｜狀態：已推 pending

- 使用者要「直接按捷徑時順便補下載離線佇列」：`cli._grab` 沒網址又是從捷徑來時，有網路 → 先 `_update_from_shortcut()`（更新程式和引擎，
  引擎先更新，網站改版時補下載比較容易成功），佇列有東西就接著走一般下載流程（backlog 就是佇列），存進 inbox 讓捷徑存照片；
  通知 = 更新結果 + 「↻ 補下載離線時記下的 N 個連結：」+ summarize（傳 version=0，避免捷徑提醒重複）。
  補下載失敗不算錯誤（回傳 0，跟分享時的 backlog 一樣）。佇列空 → 只有更新結果。
  沒網路 → 通知「沒有網路，沒辦法更新」+「還有 N 個離線時記下的連結…」。
- 使用者要「更新完通知說捷徑本身有沒有新版」：`shortcut.latest_version()` 讀**硬碟上**的 shortcut.py 的 `CURRENT_VERSION`
  （update 剛把程式換成新版，記憶體裡還是舊的），`shortcut_status_line()` 回「✓ 捷徑是最新版（第 N 版）」或「⚠ 捷徑有新版…請重新加入：README#安裝」。
- 捷徑的「If there's no input: Continue」這次沒有把 CURRENT_VERSION 加到 3：Magpie 分不出捷徑是 Continue 還是 Get Clipboard，
  加了只會讓所有人被提醒重新加入；剪貼簿沒網址時一樣會更新，iCloud 捷徑連結也已經被忽略。
- 測試：tests/test_v051.py（不連網、不跑 pip；update 都 patch 掉）。
- 使用者嫌「更新要等 pip 跑完 yt-dlp、gallery-dl」：`updater` 新增 engine_state.json（last_upgrade、last_failure_upgrade）。
  - `upgrade_engines()` 成功就記 last_upgrade，並 `forget_engine_modules()`（從 sys.modules 拿掉 yt_dlp、gallery_dl，同一次執行接著下載用新版）。
  - `maybe_upgrade_engines()`：7 天以上沒更新才跑 pip。直接按捷徑、`maybe_auto_update`（程式有新版時）都改用它；`run.py update`、電腦版按鈕、setup 照舊每次都更新。
  - 通知用 `engine_status_line()`：已更新 / 更新失敗 / 「下載引擎 N 天前更新過，這次不用等」。
  - 下載失敗（status failed，不含要登入、離線）而且有網路、用真的引擎（engines is None）、一天內沒試過 → 印「先更新下載引擎再試一次」，
    更新成功就重新 `core.grab` 一次，成功的話加「ℹ 更新下載引擎後重試成功」。測試用假引擎時不會跑 pip。
  - 測試：tests/test_v051_engines.py。

## v0.5.0（2026-12-10）— 貼文日期、重複下載提醒、cookies 過期 Telegram 提醒、Magpie 相簿｜狀態：已推 pending

**為什麼**：Threads 用嵌入版成功（使用者實測可以，多張圖、影片目前也可以）。使用者要做建議清單的 3、4、5、7、8
（6「Threads 改用網頁背後的讀取方式」等嵌入版測出有缺再做）。

**做了什麼**
- 5 貼文日期：`magpie/postdate.py`（新）。JPEG 沒有 EXIF 的補一段最小 EXIF（DateTime、DateTimeOriginal、
  DateTimeDigitized；有 JFIF APP0 就插在它後面），已有 EXIF 的不動；MP4/MOV 用 ffmpeg `-c copy -metadata creation_time`
  （iPhone 走 a-Shell 的 ffmpeg，失敗保留原檔、不留暫存）；都會改修改時間。日期來源：`Download.date`（新欄位）——
  yt-dlp 的 timestamp / upload_date、gallery-dl 開 `mtime` 後處理再讀檔案時間（比開始下載早 1 小時以上才算）、
  Threads JSON 的 taken_at（嵌入版沒有日期）。`core.grab` 在 place 之前標；設定 `post_date`（預設開）。
- 4 重複下載：`sites.canonical()`（去追蹤參數、www.、結尾 /；YouTube 只看影片 ID；threads.net = threads.com）、
  `history.find_ok()` / `duplicate_of()`：之前成功過就跳過（status duplicate，不記進最近下載、不算失敗），
  3 分鐘內再分享同一個連結就真的下載（duplicate_state.json）。通知加「↺ 之前下載過了」。設定 `skip_duplicates`。
- 7 Telegram：`notify.remind_cookies()`：cookies 7 天內過期 / 過期 / 沒登入資訊 → 傳 Telegram（同網站三天一次，
  cookie_reminder.json），每次下載時（有網路、有設 Telegram）檢查；只傳提醒文字，不傳 cookies。
- 8 電腦版：「貼上」會接在已經貼的網址後面，顯示共幾個；下載時說一次下載幾個（原本就能一次下載多個網址）。
- 3 Magpie 相簿：捷徑設定（docs/捷徑設定.md 新增 C3、「做好的樣子」改成 Magpie），程式不用改。
- README：設定表加 post_date、skip_duplicates；使用說明、Telegram、電腦版；docs/README.md 加 postdate.py。
- 測試 `tests/test_v050.py`。

**還沒做完**
- （已完成）使用者做好 C3：兩個 Save 改存 Magpie 相簿，Setup 加了兩個相簿問題（預設 Magpie），重新分享：
  https://www.icloud.com/shortcuts/e5d8f44464124607af885c62ed593ee0，README 兩處換新連結、第一次使用加「問相簿」。
- 使用者要求補兩個改進：
  - Threads 嵌入版的日期：`threads.find_embed_date()`（"taken_at"、data-utime、`<time datetime>`，自己解析 ISO 含 Z / ±hh:mm，
    Python 3.9 的 fromisoformat 不吃 Z）；inspect 的嵌入版摘要多印「發文時間」。
  - 內容一樣的不重複存：history 每筆多存 `hashes`（sha1）；`cli._drop_same_files()`：下載完 inbox 裡跟之前一樣的檔案移到
    downloads/重複的檔案（全部一樣 → status duplicate），3 分鐘內再分享的（forced）不檢查；離線佇列也當作完成。
    Magpie 讀不到照片 app，所以只認得 Magpie 自己下載過的（README 寫明）。
- Threads（使用者 inspect 錄影）：帶 threads.com cookies 時網頁 70 萬字、image_versions2 出現 9 次，但 `"code"` 只有 1 次、
  找到 0 個 → 貼文資料被包成「JSON 字串」放在另一段 JSON 裡。`_walk` 遇到看起來像 JSON、含 image_versions2 /
  video_versions / "code" 的字串就再解析；`find_media` 找不到時改用有 code 那個 dict 的 pk / id 去找同一篇的圖片資料。
  inspect 多數一個 `\"code\"`（包在字串裡的）次數。
- 使用者決定**不存相簿，改回 Recents**：docs C3 改成「不用做／怎麼改回」，「做好的樣子」改回 Recents，README 拿掉「問相簿」；
  使用者改回 Recents、刪掉相簿問題後重新分享：README 兩處換成 https://www.icloud.com/shortcuts/8051d89f73ff4e248361278b94579428。
- Weverse（使用者測 https://weverse.io/hearts2hearts/artist/4-244650612）：gallery-dl 沒有 Weverse（extractors() 查無），
  yt-dlp 不支援貼文網址（它的 Weverse 只有 live / media / moment；`dir(yt_dlp.extractor)` 查不到是因為 lazy 載入，不代表沒有）。
  新增 `engines/weverse.py`：用 yt-dlp 的 WeverseBaseIE（`ydl.get_info_extractor("Weverse")`、`initialize()` 從 cookies 拿
  we2_access_token、`_call_api()` 簽名）呼叫 `/post/v1.0/post-<ID>?fieldSet=postV1`，下載 attachment.photo、日期用 publishedAt（毫秒）。
  沒有 cookies 直接 NeedLogin；401/403 → cookies 過期；貼文裡的影片先不支援（附註）。這是 yt-dlp 的內部方法，yt-dlp 改版可能要跟著改。
  Weverse 引擎排第一，直播 / 影片網址（沒有 /artist/ /fanpost/）交給 yt-dlp。測試 tests/test_v050_weverse.py（不連網）。
- 使用者要「下載的檔案全部放進照片，不論一個或多個；存之前還是要問（選擇清單保留），只是存放位置改」：
  `magpie/convert.py`（新）：iPhone + save_to=photos 時，webm / mkv 先轉 mp4（h264_videotoolbox → libx264 → -c:v copy，音訊轉 aac），
  avif / bmp 轉 jpg，再放進 inbox；轉失敗留原檔放「檔案」。純聲音照片收不了，維持放「檔案」。捷徑不用改。測試在 tests/test_v050.py。
- 轉檔進度（使用者要求）：`convert.probe_duration()` 用 ffprobe 把長度寫進暫存檔再讀（`default_runner` / `Job.run` 新增
  `stdout_path`，iPhone 用 `> 檔案` 轉向）；ffmpeg 加 `-nostats -progress <檔案>`，背景執行緒每 2 秒讀 out_time_us，印
  「轉檔中 35%（1:10 / 3:20）」，不知道長度就印「已轉 m:ss」；轉完印花了多久。暫存檔都會刪。
- 使用者不要「照片日期改成貼文時間」（圖庫會排到發文那天，要往回捲才找得到）：`post_date` 預設改成 **關**，功能留著可以自己開。
- 使用者重新分享捷徑：README 兩處換成 https://www.icloud.com/shortcuts/a1ecb8bb9f4c44c88cee463e7c0e606c。
- 資料夾的 Import Question（Get File from Folder 的 Folder）：使用者在「Choose a Parameter」清單往下時清單自己關掉
  （可能是往下拉關掉了 sheet，也可能這個欄位不能當問題），不確定有沒有加成；README 保留「沒有問資料夾就自己選一次」。
- 照片 app 是否照 EXIF / creation_time 排序要在手機上確認。
- 使用者直接按捷徑（沒分享）時，捷徑的「If there's no input: Get Clipboard」抓到剪貼簿裡的捷徑 iCloud 連結，
  Magpie 當成「其他網站」存了捷徑 app 的預覽圖；剪貼簿空的時候則是「沒有找到網址」。使用者要「直接按捷徑＝收更新」：
  `cli._grab` 從捷徑呼叫（有 --shortcut-version）又沒有網址時，改呼叫 `_update_from_shortcut()`：
  有網路 → `updater.update_app` + `upgrade_engines` + `mark_checked`，通知寫結果；沒網路 → 通知「沒有網路，沒辦法更新」（不記佇列，沒東西可記）。
  不是從捷徑（a-Shell 手打、電腦）沒網址還是回 2「沒有找到網址」。`cli._not_media()` 忽略 icloud.com/shortcuts/ 連結。
  捷徑要把 If there's no input 改成 Continue（docs/捷徑設定.md、README「怎麼更新」已寫）；改完要重新分享 iCloud 連結、換 README 的連結。
  測試：tests/test_v040.py（patch updater，不連網、不跑 pip）。

## v0.4.10（2026-12-10）— Threads 改看嵌入版網頁｜狀態：已發佈

**為什麼**：v0.4.9 inspect 結果（不帶 cookies）：網頁 67 萬字、32 個 JSON 區塊、代碼出現 11 次，但
image_versions2 / video_versions / carousel_media 都是 0 次、login 17 次 → 沒登入時 Threads 不把貼文的圖片資料放在網頁裡。
借用 Instagram cookies 一樣 404。

**做了什麼**
- `engines/threads.py`：貼文網頁找不到時，改抓 `<貼文網址>/embed`（Threads 給其他網站嵌入用的版本，不用登入），
  從 `<img>`（srcset 取最大）、`<video>`/`<source>` 拿 cdninstagram / fbcdn 的網址；排除大頭貼（s150x150、t51.2885-19…）
  和網站圖示（static.cdninstagram.com、rsrc.php）。測試給假的 fetch 時嵌入版也用它（不真的連網）。
- `inspect` 加印嵌入版摘要（標籤數、圖庫網址數、找到幾個、幾個影片），完整網頁存 logs/embed.html。
- 測試：embed_url、嵌入版解析（srcset、&amp;、大頭貼、非圖庫網址）、下載改用嵌入版。

**還沒做完**
- 真的嵌入版網頁結構要在手機上確認（請使用者再跑 inspect / 直接分享測試）。

## v0.4.9（2026-12-10）— Threads 借 cookies 失敗就不帶 cookies 再試｜狀態：已發佈

**為什麼**：v0.4.8 實測：借用 Instagram 的 cookies 去開 Threads 貼文得到 **HTTP 404**（v0.4.7 不帶 cookies 時網頁打得開，
只是找不到圖片）；inspect 也因為 404 什麼都沒印。所以 Instagram 的 cookies 不能直接給 Threads 用（至少這樣不行）。

**做了什麼**
- `engines/threads.download`：借用的 cookies 打不開時，改成不帶 cookies 再抓一次。
- `inspect`：依序試「帶 cookies」「不帶 cookies」，兩種都印摘要（不印 cookies）；page.html 存第一個打得開的。
- 測試：借用失敗 → 不帶 cookies 成功。

**還沒做完**
- 請使用者再跑一次 inspect，看不帶 cookies 時網頁裡有沒有 image_versions2 等資料；沒有的話 Threads 是用網頁載入後
  另外的 API 拿貼文資料，要換做法（或請使用者匯出 threads.com 的 cookies 試）。

## v0.4.8（2026-12-10）— Threads 借用 Instagram cookies、inspect 指令｜狀態：已發佈

**為什麼**：v0.4.7 實測（https://www.threads.com/@…/post/DgwK7wXjzty）：「✗ threads：網頁裡找不到這篇貼文的圖片或影片」，
只存到預覽圖。這邊沒有網路，看不到 Threads 實際給手機的網頁；使用者也希望 Instagram 的 cookies 能給 Threads 用。

**做了什麼**
- `engines/threads.py`：`load_jar(as_threads=True)` 把 Instagram 的 cookies 改成送給 .threads.com / .threads.net；
  沒有 threads 的 cookies 時自動借用（畫面會說「試試看用 Instagram 的」）。`summarize_page()`：只算數字和關鍵字次數。
- `run.py inspect <網址>`：抓網頁、印摘要（大小、最後網址、標題、JSON 區塊數、代碼出現次數、image_versions2 /
  video_versions / carousel_media / login / og:image 次數、找到幾個檔案），完整網頁存 logs/page.html（只在手機上），不印 cookies。
- README 指令表加 inspect；測試補在 tests/test_v047.py。
- cookies 自己解析（不用 MozillaCookieJar）：雲端 Windows Python 3.9 測出 3.9 會漏掉 `#HttpOnly_` 開頭的行，Instagram 的 sessionid 就是這種。

**還沒做完**
- 請使用者貼 inspect 的結果，照真的網頁結構修 threads 引擎。

## v0.4.7（2026-12-10）— Threads 自己讀貼文資料｜狀態：已發佈

**為什麼**：使用者測 Threads（https://www.threads.com/@…/post/DguKzJok0eg）：gallery-dl、yt-dlp 都說不支援，
只存到預覽圖。在 a-Shell 查 `gallery_dl.extractor.find()` 對 threads.net 和 threads.com 都回傳 None：gallery-dl 沒有 Threads。
同一時間 Instagram 有 cookies 後 20 張圖集成功。

**做了什麼**
- `magpie/engines/threads.py`（新，只用標準函式庫）：抓貼文網頁（有 threads cookies 就帶上），讀所有
  `<script type="application/json">`，找 `code` 等於網址裡貼文代碼的那篇（不會抓到回覆），carousel_media 每一張
  取影片（video_versions）或最大的圖（image_versions2.candidates 面積最大）；只下載這些網址。
- `sites.py`：Threads 的引擎順序改成 threads → gallerydl → ytdlp → ogmeta；登入提示不再寫「貼給 Claude」
  （其他使用者也會看到），改成「匯出 threads.com 的 cookies」。
- README 網站表、docs/README.md 引擎說明更新。
- 測試 `tests/test_v047.py`（用假的網頁 JSON：代碼、圖集、最大圖、影片、回覆不算、壞 JSON、假網路下載）；
  兩個舊測試補上 threads 引擎名稱、`opener.open`（開網址不是開檔案）。

**還沒做完**
- 真的 Threads 網頁結構只能在手機上確認（這邊沒有網路）；請使用者用同一個連結再試，失敗看 `✗ threads：` 的原因。

## v0.4.6（2026-12-10）— 改回「多個檔案時取消不要的再存」｜狀態：已發佈

**為什麼**：v0.4.4 改成全部直接存後，使用者發現沒辦法決定哪些不要；要的是「2 個以上時問我、全部先勾好，
我取消不要的，其他直接存」。使用者在手機上把 Count / If Count > 1 / Choose from List（Select Multiple +
Select All Initially）/ Save Selected Item 加回去（錄影檢查排列正確），重新分享。

**做了什麼**
- README 兩處連結換成 https://www.icloud.com/shortcuts/46bd82ab02ba4faea74fe2af42007da0；「使用」「第一次使用」改回有清單的說法。
- docs/捷徑設定.md：「做好的樣子」、表格、C2 改回選擇清單（強調 Select All Initially：全部先勾好，取消不要的）。
- 測試檢查文件包含 Choose from List、Select All Initially、Count。Magpie 程式不用改（stash_inbox 會處理沒存的）。

**還沒做完**
- 使用者還沒回報選擇清單有沒有縮圖。

## v0.4.5（2026-12-10）— 換上「全部直接存」的捷徑連結｜狀態：已發佈

- 使用者在手機上拿掉選擇清單（截圖確認：If has any value → Save Get Contents of Folder → rm），重新分享。
- README「安裝」和「給其他人用」換成 https://www.icloud.com/shortcuts/635bc65fc493446793ff5e2cd3224828。
- 使用者問「這樣是不是沒辦法決定哪些要存」：是，全部存進照片，不要的在照片 app 刪；
  想要的話可以另外做第二個捷徑「Magpie 選擇」（有選擇清單），兩個都會出現在分享選單（待使用者決定）。

## v0.4.4（2026-12-10）— 全部直接存、cookies 過期提醒、電腦版只開一個視窗｜狀態：已發佈

**為什麼**：使用者要「下載的圖片、影片直接進照片，不論多寡」（拿掉 v0.4.1 的選擇清單），並要求做上一版列的改進：
cookies 過期提早提醒、Instagram 只抓到 1 張時提醒 cookies、電腦版同時開兩個視窗不合併。

**做了什麼**
- 捷徑：拿掉選擇清單（Count / If / Choose from List），全部直接存。這是捷徑的改動，Magpie 程式不用改；
  `docs/捷徑設定.md` 的 C2 改成「怎麼拿掉清單」，「做好的樣子」改回單一 Save；README 同步。捷徑版本維持 2。
  `core.stash_inbox()` 保留（照片存失敗留下的檔案，下次移到 downloads/未存進照片）。
- `engines.cookie_status/cookie_warning`：只讀各網站代表登入的 cookie（AUTH_COOKIES，例如 Instagram 的 sessionid）
  的名稱和到期時間，不讀內容：7 天內過期 / 已過期 / 沒有登入資訊 → `⚠` 提醒，寫進 Result.notes，通知最多顯示 2 行。
  有 cookies 還 NeedLogin 時，訊息改成「cookies 可能已經失效」。doctor 顯示每個 cookies 檔「登入有效到 日期」。
- Instagram 沒 cookies、gallery-dl 或 yt-dlp 只抓到 1 個檔案時，加「ℹ 只抓到 1 個：如果貼文不只 1 張，要放 cookies」。
- `magpie/single.py`（新）：電腦版第一個視窗在 127.0.0.1 隨機埠聽，埠號和隨機密碼寫在 Magpie/window.lock；
  再打開時把動作（只接受 show / grab-clipboard / run-queue / history）交給它就結束，視窗跳到最前面。
  密碼不對或不認得的動作直接丟掉；關掉時刪 lock；舊的 lock（沒人在聽）當作沒有視窗。
  `gui.main` 接上，`App.handle_command`；GUI 自我檢查加 handle_command。
- 測試 `tests/test_v044.py`（單一視窗、cookies 狀態、通知、失效訊息、IG 只 1 個提示），test_v043 doctor 改用含 sessionid 的假 cookies。

**還沒做完**
- （v0.4.5 已完成）手機上拿掉選擇清單、重新分享，README 換上新連結。

## v0.4.3（2026-12-10）— cookies 檔名不用改、只抓到預覽圖時明說｜狀態：已發佈

**為什麼**：使用者放了 Instagram cookies 還是只存到一張 640×640 方形預覽圖（`instagram_preview_1.jpeg`）。
doctor 顯示「登入 cookies：沒有」：檔案在對的資料夾，但檔名是匯出預設的 `www.instagram.com_cookies.txt`，
Magpie 只認 `instagram.txt`；gallery-dl、yt-dlp 失敗的原因也沒顯示，備用的 ogmeta 存了預覽圖還算「完成」。
使用者用 a-Shell 改名後（`grep -c sessionid` = 1），gallery-dl 抓到 5 張原圖。使用者要求下載功能簡單易懂。

**做了什麼**
- `engines.cookie_site_key()`：檔名裡有網站名稱或網域（www.instagram.com_cookies.txt、instagram.txt.txt、x.com_cookies.txt…）就認得；
  短的名字（x、fb）要整段相同才算（`.txt` 的 x 不算）。`cookie_file_for` 先找標準檔名，再找這種檔名，最後 cookies.txt。
- `doctor`：列出 cookies 資料夾每個檔案對應哪個網站，認不出的標 ✗ 並說明（不印內容）。
- `core.grab`：每種方式失敗時印「✗ 引擎：原因」（捷徑模式也看得到）；ogmeta 成功時 `Result.preview = True`，
  沒 cookies 時附上網站的登入提示。`shortcut.summarize`：預覽圖會加一行「⚠ 只抓到網頁預覽圖，不是原檔…」。
- `gallerydl.configure`：`output.mode = null`，不再把每個檔案的完整路徑（綠色長路徑）印在 a-Shell。
- README cookies 第 3 步改成「不用改檔名」。
- 測試 `tests/test_v043.py`。

**還沒做完**
- 選擇清單有沒有縮圖：請使用者用這則 5 張的 IG 貼文從捷徑測。

## v0.4.2（2026-12-10）— 換上有「選要存哪些」的捷徑連結｜狀態：已發佈

**為什麼**：使用者在手機上加好 C2（Count → If > 1 → Choose from List → Save Selected Item）和 D（Import Question），
多檔案清單照錄影檢查過排列正確，重新分享了捷徑。

**做了什麼**
- README「安裝」和「給其他人用」換成新連結 https://www.icloud.com/shortcuts/22902463ef684427858c2e100e02d617。
- docs/捷徑設定.md：Choose from List 的結果變數實際叫 **Selected Item**（文件原本寫 Chosen Item）。
- `cli.ShortcutLog`：捷徑模式 a-Shell 畫面只顯示簡短進度（隱藏 yt-dlp 的「（提醒）」英文警告、「用 xx 下載…」等細節），
  每一行完整寫進 `logs/shortcut.log`（每次覆蓋，只留最近一次）。使用者要求。
- 注意：使用者另外貼過一個 3bcfbbc9… 的連結，那是別人的「AIO Downloader」，不是 Magpie，不要放進 README。

**還沒做完**
- Instagram 圖集沒有 cookies 只抓到 1 張（使用者實測）：要放 cookies（README 有寫）。
- 使用者看了 AIO Downloader 的捷徑（錄影）：它把網址送到 aiodownloader.io/shortcuts/v4.php，由伺服器決定動作、
  很多網站由伺服器下載（所以不跳 a-Shell、IG 不用自己的 cookies），也會用 a-Shell。討論後**決定維持 A**
  （全部在手機上下載）：不架伺服器（要錢、風險在使用者身上、違反「不執行遠端給的東西」）；也不做「捷徑先自己抓」的
  快速模式（實際只幫得到 Pinterest 單張圖片，畫質較低或副檔名對不上會失敗，還要再手動加約 8 個動作）。
- 多檔案選擇清單維持「2 個以上就問」（使用者決定）。
- Choose from List 會不會顯示縮圖還不知道（要用真的多檔案貼文測）。

## v0.4.1（2026-12-10）— 多個檔案時選要存哪些、給朋友看的安裝教學、捷徑文件照實際畫面修正｜狀態：已發佈

**為什麼**：使用者照 docs/捷徑設定.md 在手機上把捷徑改成第 2 版，實測成功（YouTube 分享 → a-Shell 下載 → 回到捷徑 →
存進照片 → 通知「✓ 存進照片：1 個檔案」）。接著要求：很多檔案時讓使用者選要下載哪些；安裝教學寫進 README，
直接傳 GitHub 網址給別人；文件裡和實際畫面不同的地方修正（使用者同意了）。

**做了什麼**
- 選要存哪些：做在捷徑裡（Count → If Count > 1 → Choose from List，Select Multiple + Select All Initially →
  Save Chosen Item；1 個檔案直接存）。檔案都已經下載好才選：下載前先選要 Magpie 和捷徑來回兩次，捷徑做不到；
  圖集下載很快，先下載再選比較實際。
- `core.stash_inbox()`：從捷徑來的每次下載開始前，把 inbox 裡上次沒存的（按了取消、或存照片失敗）移到
  `downloads/未存進照片`（不刪），通知會說移了幾個。不是從捷徑來的（電腦、直接打指令）不動 inbox。
- `docs/捷徑設定.md`：變數叫 output（不是 Shell Result）；Get File from Folder 要選藍色資料夾圖示（不是黃色 a-Shell 的）；
  選變數用「長按 → Select Variable」；最後的 cat 打開 Keep going after an error；新增 C2「很多檔案時選要存哪些」；
  E 加「iCloud 連結是快照，改了要重新分享」。
- README：「給其他人用」加 iPhone 第一次使用的完整教學（含捷徑連結、選 a-Shell 資料夾、自動安裝、常見狀況）；
  「使用」「暫存檔和清理」加多檔案選擇和「未存進照片」；安裝第 2 步換成第 2 版捷徑連結 9ec2fd4c…（拿掉第 1 版連結）。
- 測試：leftover 移走、非捷徑不動 inbox、文件包含新步驟且沒有 Shell Result、README 有教學和 iCloud 連結。
- 捷徑版本維持 2（只有使用者自己有第 2 版，改完重新分享即可）。

**還沒做完**
- （v0.4.2 已完成）手機上加好 C2、D，重新分享，README 換上新連結。
- Choose from List 會不會顯示照片縮圖，要在手機上看。

## v0.4.0（2026-12-10）— 捷徑第 2 版：自己安裝 Magpie、版本提醒、通知顯示結果｜狀態：已發佈

**為什麼**：使用者想直接從手機把捷徑分享給別人。第 1 版捷徑分享出去，對方還要先在 a-Shell 貼安裝指令、
而且「Get contents of folder」選的 inbox 資料夾到別人手機上會失效（inbox 也要裝好才存在）；捷徑本身也不會自動更新。

**做了什麼**
- `magpie/shortcut.py`（新）：`CURRENT_VERSION = 2`；捷徑要填的指令 `COMMAND`（一段 `python -c`）：有
  `~/Documents/Magpie/app/run.py` 就直接跑（離線也行），沒有就下載 main 的 `install.py` 安裝。a-Shell 不支援 `&&`，
  所以 `;` 都在 Python 的引號裡。`summarize`/`write_notice`：下載結果寫成 `Magpie/notice.txt` 一兩行，捷徑用
  `cat`（Extension）拿來顯示通知。`remind_if_old`：第 1 版捷徑在 a-Shell 畫面提醒、一天停 6 秒一次。
- `magpie/cli.py`：`--shortcut-version N`。從捷徑來時不管成功、沒有網址、還是程式出錯，最後一定 `open shortcuts://`
  （以前「沒有找到網址」會直接結束，捷徑卡在等待返回）。每次先刪掉舊的 notice.txt。setup 改成指到 README 的捷徑連結。
- `install.py`：可以從捷徑的指令 exec 進來；裝好後接著用捷徑的參數下載（`importlib.invalidate_caches()` 讓剛裝的
  yt-dlp 找得到）；沒網路裝不了時，把網址記進 `queue.json`（和 magpie/queue.py 同格式）、寫 notice、跳回捷徑。
- 新捷徑拿檔案：Apple 的「Get File from Folder」（資料夾 = a-Shell 本身，路徑 `Magpie/inbox`）→ Get Contents of Folder。
  a-Shell 本身打開過就存在，所以可以設成「加入時的問題」（Import Question）讓對方加入時就選。
- 沒用 a-Shell 自己的「Get File」動作（原本想的「不用選資料夾」的方法）：它只能讀 $SHORTCUTS 資料夾，而且 2026 年
  iOS 27.2 有問題（a-Shell issue #1138：不勾 as a copy 會讓捷徑當掉、勾了大檔案會逾時；#1265：第二次執行拿不到檔案）。
- 文件：`docs/捷徑設定.md` 改成第 2 版（從第 1 版改過去的步驟、Import Question、測試）；README「安裝」改成
  裝 a-Shell → 加捷徑 → 分享，第一次自動安裝；`發佈與更新.md` 加「捷徑怎麼拿到新版」；docs/README.md 加 shortcut.py。
- 測試 `tests/test_v040.py`：指令拆開後的樣子、文件和程式的指令一致、已安裝時 bootstrap 真的跑 run.py、
  沒安裝時用假網路走完 下載 install.py → 安裝 → 接著執行、沒網路時記進佇列、版本提醒、notice 內容、出錯也跳回捷徑。

**還沒做完**
- （v0.4.1 已完成）手機上改好捷徑、重新分享，README 換上第 2 版連結。
- a-Shell 實際解析這段 `python -c` 的情況只能在手機上確認（電腦上用 shlex 模擬）。
- Import Question 能不能選「Folder」要在手機上看；不行的話對方要自己點一次資料夾。
- 舊的待辦：Threads/Weverse/Instagram 真連結測試、iPhone 匯出 cookies、電腦版單一視窗。

## v0.3.0（2026-12-10）— 最近下載、Telegram 通知、工作列右鍵選單、Mac 圖示｜狀態：已發佈

**為什麼**：使用者把上一版列的「可改進的地方」全部要做。另外 iPhone 實際走完整條流程（YouTube Short 1080×1920，
H.264+AAC，iPhone 上 ffmpeg 合成成功；手機也自動更新到 v0.2.1），建捷徑時發現說明和實際畫面不同。

**做了什麼**
- `magpie/history.py`：最近下載紀錄（history.json，最多 300 筆，離線記下的也有一筆）；`run.py history`；電腦版「最近下載」視窗（雙擊開資料夾）。
- `magpie/notify.py`：下載完傳 Telegram（可選）。`run.py telegram <token>` 自動找聊天 ID、傳測試訊息；token 只存在裝置的
  config.json、設定清單不顯示；沒網路不傳；傳送失敗不影響下載。
- `magpie/desktop.py`：Windows 工作列右鍵選單（Jump List，ICustomDestinationList）：下載剪貼簿裡的網址、補下載離線連結、
  最近下載、開啟下載資料夾。捷徑紀錄 MARKER_VERSION 3，舊捷徑自動重建。`gui.main` 接 --grab-clipboard / --run-queue / --history。
- `Magpie.app`：Mac 的 app 包（Info.plist、magpie.icns、啟動腳本找有 tkinter 的 Python → `run.py launch`），可以放進 Dock。
- iPhone 一行安裝：`python -c "…exec(urlopen(install.py))"`（a-Shell 不支援 &&）；setup 印短路徑 `~/Documents/…`。
- `docs/捷徑設定.md` 照使用者實際操作的畫面重寫（Get URLs 會自動帶出 Receive 區塊、a-Shell 的「Open the app… yes / no」、
  If 會預選 File Size 要改成 File、Smart Punctuation 要關）；README 放上 iCloud 捷徑連結，一鍵加入。
- `sites.extract_urls`：網址外面是彎引號 “ ” ‘ ’ 也認得。
- 暫存清理：`core.cleanup_tmp()` 每次下載前清掉被中斷留下、超過 1 小時的 `Magpie/tmp`；新增 `run.py clean`（全部暫存、壞掉的設定備份；不動 downloads、inbox）。
- 使用者要求「更新相關、清暫存都要放進 repo」：README 加「怎麼更新」「暫存檔和清理」；CLAUDE.md、AGENTS.md 加規則；`發佈與更新.md` 加版本號、更新說明、暫存檔段落。
- 使用者要讓其他人也能用、由他這邊更新：README 加「給其他人用」（iPhone 3 步、電腦下載 zip）；電腦版（非 git 資料夾）視窗打開時
  在背景每天檢查一次 main（`updater.startup_check`），Windows 用「直接蓋過去」的方式更新（執行中的資料夾不能改名）；`發佈與更新.md` 加「其他使用者怎麼拿到新版」。
- `doctor`：Python < 3.10 時提醒（最新 yt-dlp 需要 3.10；使用者的 a-Shell 是 Python 3.13）；不再把 ffmpeg 版本資訊印滿畫面。

**還沒做完**
- Threads、Weverse、Instagram 等使用者用真的連結試過再補強。
- iPhone 上直接匯出 cookies（目前要在電腦匯出再傳到手機）。
- 電腦版同時開兩個 Magpie 視窗時不會合併成一個（從工作列右鍵選單點也會開新視窗）。

## v0.2.1（2026-12-10）— 可以釘選到工作列｜狀態：已發佈

**為什麼**：使用者要求電腦版「一樣要能釘選到工作列」。v0.2.0 的視窗有設程式 ID（AppUserModelID），但捷徑檔沒有；
這樣釘選時 Windows 找不到對應的捷徑，會釘成 pythonw（Python 圖示、點了不會開 Magpie）。

**做了什麼**
- `magpie/desktop.py`：建捷徑後用 PowerShell + C#（IPropertyStore）把 `System.AppUserModel.ID = Yeep112.Magpie` 寫進捷徑，
  再讀回來確認；寫不進去會警告。可以指定放捷徑的資料夾（測試用，不碰真的桌面）。
- 捷徑紀錄加上版本（MARKER_VERSION = 2）：v0.2.0 建的舊捷徑，下次從桌面圖示打開時在背景自動重建（`gui.main`）。
- 雲端 Windows 測試真的建一個捷徑（在暫存資料夾），檢查程式 ID、圖示、參數。
- 順便：iPhone 安裝說明改成分兩行（a-Shell 不支援 `&&`，使用者照舊說明裝失敗）。

**還沒做完**
- Windows 不讓程式自己釘選到工作列，要使用者按一次右鍵 →「釘選到工作列」（README 有寫）。

## v0.2.0（2026-12-10）— 電腦版視窗和桌面圖示｜狀態：已發佈

**為什麼做**：使用者問「電腦端的軟體怎麼開，要有 icon」。v0.1.0 在電腦上只有命令列。

**做了什麼**
- `magpie/gui.py`：tkinter 視窗。網址欄（剪貼簿有網址會自動填）、貼上、下載、畫質、只要聲音、開啟下載資料夾、
  補下載離線連結、更新下載引擎、cookies 資料夾、免責聲明；下載在背景 `Worker` 執行，可以連續排好幾個。
- `magpie/desktop.py` + `Magpie.bat`（Mac：`Magpie.command`）：第一次打開自動裝 yt-dlp、gallery-dl，用 PowerShell
  在桌面和開始選單建立有 Magpie 圖示的捷徑（目標 pythonw.exe，不會跳黑色視窗）；圖示被刪掉下次打開會重建。
  Windows 工作列也顯示 Magpie 圖示（AppUserModelID）、高解析度螢幕不糊（DPI aware）。
- `assets/magpie.ico`、`assets/magpie.png`：自己畫的原創圖示（喜鵲 + 下載箭頭）。
- `core.place`：照片待存區只在 iPhone 用；電腦一律存到 downloads/<網站>。`cli.cmd_grab` 可以把訊息送到任何地方（給視窗用）。
- 使用者新規則「測試完要刪掉暫存資料」：寫進 CLAUDE.md，新增 `tests/test_zz_cleanup.py` 檢查沒有留下暫存資料夾。
- 雲端測試加上視窗自我檢查（`run.py gui --selftest`）：980×640、720×480、125% 縮放都檢查沒有元件被切掉，
  用假的引擎下載一次；Windows、Mac 會截圖（Actions 的 artifact），Linux 用 xvfb。

**還沒做完**
- Mac 的 `Magpie.command` 沒有自訂圖示（要做成 .app 才有）。
- Claude 這邊的電腦沒有 tkinter，視窗只在雲端測過、看截圖確認。

## v0.1.0（2026-12-10）— 第一版｜狀態：已發佈

**為什麼做**：使用者原本用「AIO Downloader 2」捷徑。看過它的每一步後發現它是「遙控器」設計：把連結送到
aiodownloader.io，伺服器回傳指令，捷徑照做（打開任意網址、跳訊息後重新開機、交給 a-Shell mini 執行指令…）。
功能和行為都由別人的伺服器決定，所以重寫成全部在自己手機上跑、程式碼看得到、可以隨時加功能的版本。

**做了什麼**
- 架構：iPhone 捷徑 + a-Shell 的 Python；下載引擎 yt-dlp、gallery-dl（免費、開源），加上只用內建函式庫的網頁預覽備案（ogmeta）。
- 網站：YouTube、Instagram、Facebook、Threads、Weverse、Pinterest、X、TikTok，每個網站依序試多個引擎（`magpie/sites.py`）。
- Pinterest app 分享的是「Found a gif… https://pin.it/xxxx」：先從文字找出網址，pin.it 短網址先展開成完整網址再下載（`core.expand_short_url`）；展開失敗就用原網址（gallery-dl 也認得 pin.it）。
- 照片 app 吃得下的格式放 `Magpie/inbox` 給捷徑存進照片；其他放 `Magpie/downloads/<網站>`。
- iPhone 上 yt-dlp 叫不到 ffmpeg：分開下載的影像 + 聲音自己用 ffmpeg 合成，失敗改抓單一檔（`engines/ytdlp.py`）。
- 離線佇列：沒網路先記下來，有網路時下載任何東西都順便補抓；失敗 5 次停止自動重試（`magpie/queue.py`）。
- 需要登入的網站用使用者自己匯出的 cookies（`Magpie/cookies/<網站>.txt`），不要密碼。
- 設定（`config.json`）：save_to、quality、audio_only、merge_hd、keep_copy、use_cookies、auto_update…
- 手機自動更新：每天檢查一次 GitHub main（`magpie/updater.py`）；開發資料夾（有 .git）不自我更新。
- 電腦的收更新：`收更新.bat` → `tools/receive.py`（抓 pending → 確認雲端測試 → 本機測試 → 推 main → 清掉 pending）。
- 免責聲明：`magpie/legal.py`、`DISCLAIMER.md`、README（使用者要求：版權問題與開發者無關）。
- 測試：75 個 unittest（含用假的 GitHub 走一次收更新；雲端有裝 yt-dlp、gallery-dl，所以檢查它們用法的測試也都有跑）；雲端 Windows、Mac、Linux、Windows Python 3.9（新的 Ubuntu 26.04 已經裝不到 3.9）。

**還沒做完 / 要在真的 iPhone 上確認的**
- 還沒在真的 iPhone 上跑過：a-Shell 的 Execute Command（in App / in Extension）選項名稱、`open shortcuts://` 回捷徑、
  in Extension 的 `rm` 能不能清到 `~/Documents/Magpie/inbox`、a-Shell 裡 `os.system("ffmpeg …")` 合成。
- Threads、Weverse 的支援要用真的連結測過再補強。
- 最新的 yt-dlp 已經不支援 Python 3.9（3.9 只裝得到 2025.10 版）：a-Shell 的 Python 若是 3.9，網站改版後可能抓不到，`doctor` 會顯示版本。
- 捷徑要使用者照 `docs/捷徑設定.md` 手動建（iOS 匯出的捷徑檔有簽章，沒有 Mac 不能直接改檔產生）。
