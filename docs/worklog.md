# 開發紀錄

新的寫在最上面。每一筆：版本、日期、改了什麼、改哪些檔案、為什麼、還沒做完的、狀態。

## v0.1.0（2026-12-10）— 第一版｜狀態：已推 pending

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
