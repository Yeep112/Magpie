# 開發紀錄

新的寫在最上面。每一筆：版本、日期、改了什麼、改哪些檔案、為什麼、還沒做完的、狀態。

## v0.3.0（2026-12-10）— 最近下載、Telegram 通知、工作列右鍵選單、Mac 圖示｜狀態：已推 pending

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
