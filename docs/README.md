# Magpie 開發文件

## 流程

```
分享選單 → 捷徑「Magpie」
  → a-Shell（in App）：python ~/Documents/Magpie/app/run.py --shortcut "<網址>"
       cli.cmd_grab
         ├─ 沒網路 → queue.add（離線佇列），結束
         ├─ 有網路 → 先補下載佇列裡的連結
         └─ core.grab（每個網址）
              sites.detect → 依序試這個網站的引擎（engines/ytdlp、gallerydl、ogmeta）
              → core.place：照片 app 吃得下的 → Magpie/inbox；其他 → Magpie/downloads/<網站>
       → 寫 last_run.json → 每天一次 updater.maybe_auto_update → open shortcuts://（回到捷徑）
  → 捷徑：等待返回 → 取得 Magpie/inbox 的檔案 → 儲存到相簿 → a-Shell（in Extension）rm 清空 inbox
```

## 檔案

| 檔案 | 內容 |
|---|---|
| `run.py` | 進入點（a-Shell 和捷徑呼叫的就是它） |
| `install.py` | 手機第一次安裝：下載 main.zip → `~/Documents/Magpie/app` → `setup` |
| `magpie/cli.py` | 命令列：下載、done、queue、config、doctor、update、setup |
| `magpie/core.py` | 一個網址的完整流程、檔案放哪裡、last_run.json |
| `magpie/sites.py` | 網址判斷、每個網站的引擎順序、登入提示 |
| `magpie/engines/` | 下載引擎：`ytdlp`（影片）、`gallerydl`（照片 / 圖集）、`threads`（Threads 貼文：讀網頁裡的 JSON，內建）、`weverse`（Weverse 貼文：借用 yt-dlp 的 WeverseBaseIE 登入和簽名呼叫 `/post/v1.0/post-<ID>`，下載 attachment.photo）、`ogmeta`（網頁預覽，內建、不需套件） |
| `magpie/config.py` | 設定（config.json）、預設值、檢查 |
| `magpie/queue.py` | 離線佇列（queue.json） |
| `magpie/yeepstatus.py` | 電腦版給 Yeep Hub 卡片的即時數據（離線佇列、最近下載）；手機和測試不寫 |
| `yeep.json` | 讓 Yeep Hub 認得這個資料夾（YeepHub 的 `tools/make_yeep_json.py magpie` 產生） |
| `magpie/updater.py` | 手機自動更新（GitHub main.zip）、更新 yt-dlp / gallery-dl |
| `magpie/paths.py` | 資料夾位置、`is_ios()` |
| `magpie/media.py` | 檔案類型、檔名整理 |
| `magpie/legal.py` | 免責聲明文字 |
| `magpie/history.py` | 最近下載紀錄（history.json） |
| `magpie/notify.py` | Telegram 通知（可選；token 只存在裝置） |
| `magpie/convert.py` | 照片 app 不收的格式先轉好：webm / mkv → mp4（h264_videotoolbox → libx264 → 只換容器）、avif / bmp → jpg；失敗留原檔 |
| `magpie/postdate.py` | 照片 / 影片標上貼文時間：JPEG 補 EXIF 日期（沒有 EXIF 的才補）、MP4 用 ffmpeg 改 creation_time（-c copy）、改修改時間 |
| `magpie/shortcut.py` | iPhone 捷徑：版本（CURRENT_VERSION）、捷徑裡要填的指令（自動安裝的 bootstrap）、給捷徑通知用的 notice.txt、舊捷徑提醒 |
| `magpie/gui.py` | 電腦版視窗（tkinter）、背景下載 Worker、雲端用的 `selftest`（排版、125% 縮放、截圖） |
| `magpie/desktop.py` | 電腦版啟動：裝下載引擎、建立桌面 / 開始選單圖示（PowerShell）、用 pythonw 開視窗 |
| `Magpie.bat` / `Magpie.command` | 電腦版的啟動檔（呼叫 `run.py launch`） |
| `Magpie.app/` | Mac 的 app 包（圖示 magpie.icns；`Contents/MacOS/Magpie` 找有 tkinter 的 Python 再跑 `run.py launch`） |
| `assets/` | 圖示（magpie.ico、magpie.png；自己畫的原創圖） |
| `tools/receive.py` | 電腦上的收更新（`收更新.bat` 呼叫） |

## 電腦版

- `Magpie.bat` → `run.py launch` → 沒裝 yt-dlp / gallery-dl 就 pip 安裝 → 沒有圖示就建立（桌面、開始選單，目標是 pythonw.exe + `run.py gui`）→ 用 pythonw 開視窗（沒有黑色命令列視窗）。
- Windows 捷徑：WScript.Shell 建捷徑 → C#（PowerShell Add-Type）寫入 AppUserModelID = `Yeep112.Magpie`（和視窗一致，才能正確釘選）→ 設定工作列右鍵選單（Jump List）。
- 電腦上沒有「照片待存區」：`core.place` 只有在 iPhone 才放 inbox，電腦一律放 downloads/<網站>。
- 電腦的 D:\Magpie 是 git 資料夾：程式靠 收更新.bat 更新，不會自我更新。

## 加功能的地方

- **新網站**：`sites.SITES` 加一筆 `Site(代號, 名稱, 網域, 引擎順序, 登入提示)`，`tests/test_sites_media_config.py` 加網址。
- **新的下載方式**：`magpie/engines/` 加模組（`NAME`、`available()`、`download(job)`），放進 `engines.load_engines()`。
- **新設定**：`config.SETTINGS` 加一筆（預設值、說明、允許的值），README 的設定表也要加。

## iPhone（a-Shell）要注意的

- Python 只能在 a-Shell「App」裡跑（捷徑的 Execute Command 要選 in App）；跑完用 `open shortcuts://` 回捷徑。
- `ffmpeg`、`pip`、`open` 是 a-Shell 內建指令：用 `os.system`，不能用 subprocess / shutil.which。
- yt-dlp 在 iPhone 上找不到 ffmpeg，高畫質的影像、聲音會分成 `xxx.f137.mp4` + `xxx.f140.m4a`；
  `engines/ytdlp.merge_parts` 自己用 ffmpeg 合成，失敗就改抓單一檔。
- 檔案位置：`~/Documents/Magpie` = 「檔案」app 的 我的 iPhone › a-Shell › Magpie。

## a-Shell 的指令列

- **不支援 `&&`、`;` 這類把多個指令接在一起的寫法**（會被當成前一個指令的參數）。給使用者的安裝步驟要分成一行一個指令。

## 測試

```
python -m unittest discover -s tests -t .
```
沒裝 yt-dlp / gallery-dl 時，檢查它們 API 的幾個測試會略過；雲端測試會裝最新版，全部都跑。
