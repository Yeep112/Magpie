# Magpie 🐦‍⬛

把 Instagram、Facebook、Threads、Weverse、YouTube、Pinterest、X、TikTok 的**照片和影片**，從 iPhone 的分享選單直接存進「照片」。

- **全部在你自己的 iPhone 上下載**（a-Shell 裡的 Python + 開源的 yt-dlp、gallery-dl），不經過任何第三方下載網站，也不會執行網站傳回來的任何指令。
- **沒網路也能按**：先把連結記下來，下次有網路時自動補下載。
- **每天自動更新**：只會更新到開發者測試、發佈過的版本。
- 免費。
- 連到哪裡、誰看得到什麼、怎麼全部刪掉：**[誰看得到你的資料](docs/隱私.md)**。

> ⚠️ 使用前請先看 [免責聲明](#免責聲明)。

---

## 安裝（第一次，約 3 分鐘）

1. App Store 安裝 **a-Shell**（免費。注意不是 a-Shell mini，mini 沒有 Python），**打開一次**再關掉。
2. **加入 Magpie 捷徑**：在 iPhone 上打開捷徑的 iCloud 連結 → 按「加入捷徑」（Add Shortcut）。
   https://www.icloud.com/shortcuts/a1ecb8bb9f4c44c88cee463e7c0e606c
   問你資料夾時，選 **我的 iPhone › a-Shell**（選 a-Shell 本身，右上角「打開」）。
   （這是第 2 版捷徑，會自動安裝 Magpie。加過舊版捷徑的請刪掉、改加這個。）
3. 在任何 app 按「分享」→「Magpie」。**第一次會自動安裝 Magpie**（要網路，約 1～2 分鐘，會看到 a-Shell 在跑），裝好接著下載。
   第一次跳出的「允許…？」（a-Shell、照片、檔案）都選允許。
4. （只有自動安裝失敗時）手動安裝：打開 a-Shell，貼上這**一行**、按 Enter：
   ```
   python -c "import urllib.request as u;exec(u.urlopen('https://raw.githubusercontent.com/Yeep112/Magpie/main/install.py').read())"
   ```
   （a-Shell 不支援 `&&`，所以不能用 `curl … && python …` 的寫法。）

加入捷徑後如果沒有問資料夾：打開捷徑，點「Get File from Folder」那一步的資料夾，選 **我的 iPhone › a-Shell**。
想自己從頭建、或想知道每一步在做什麼：見 [docs/捷徑設定.md](docs/捷徑設定.md)。
捷徑有新版時，Magpie 會提醒你「請重新加入新的捷徑」，回到這裡加入新的連結就好（舊的刪掉）。

## 使用

在 Instagram / YouTube / Pinterest… 按「分享」→ 選 **Magpie**。
會跳到 a-Shell 下載，完成後自動回到捷徑，把照片和影片存進「照片」，最後通知顯示結果。
一次有 2 個以上檔案（例如 Instagram 圖集）時會跳出「要存哪些？」清單：**全部已經打勾**，把不要的取消勾選、按完成，
其他的就直接存進照片。只有 1 個檔案時不問、直接存。
沒存的（取消勾選、按了取消、或存照片失敗），下次會移到「檔案」app：**我的 iPhone › a-Shell › Magpie › downloads › 未存進照片**。

- **日期**：存進照片的是**下載的時間**，在圖庫最上面馬上看得到。想改成貼文發布的時間：`config post_date=true`（會排到發文那天的位置）。
- **下載過的不重複存**：同一個連結之前下載過，或換了連結但內容一模一樣（例如別人轉貼的同一張圖），通知會寫「之前下載過了」，
  一樣的檔案放在「檔案」app 的 Magpie › downloads › 重複的檔案；真的要再存一次，3 分鐘內再分享一次。
  （Magpie 看不到你的照片 app，所以只認得 Magpie 自己下載過的。）

照片 app 不收的影片、圖片格式（webm、mkv、avif…）會先自動轉成 mp4 / jpg 再存進照片（用 a-Shell 的 ffmpeg）。
只有**純聲音**（例如 `audio_only` 抓的 m4a）照片 app 收不了，會放在「檔案」app：**我的 iPhone › a-Shell › Magpie › downloads**。

## 支援的網站

2026 年 12 月整理。✓ = 有專門做的下載方式；△ = 有條件，看備註。網站常改版，這張表不是即時檢查的結果：突然抓不到時先按更新。

| 網站 | 狀態 | 備註 |
|---|---|---|
| YouTube | ✓ | 影片、Shorts；`audio_only=true` 可以只抓聲音 |
| Instagram | ✓ | 貼文、圖集、Reels；**多半要登入**（放 cookies，見下面） |
| Facebook | ✓ | 公開的影片、Reels；私人 / 社團要 cookies |
| Pinterest | ✓ | 圖片、GIF 原檔、影片；Pinterest app 和網頁都可以（app 分享的 pin.it 短網址會自動展開） |
| X（Twitter） | ✓ | 有些貼文要 cookies |
| TikTok | ✓ | |
| Weverse | △ | 藝人貼文、粉絲貼文的照片（Magpie 借用 yt-dlp 的 Weverse 登入讀貼文）；直播、影片交給 yt-dlp；**一定要 weverse.io 的 cookies** |
| Threads | △ | Magpie 自己讀貼文資料（下載引擎不支援 Threads）；圖集、影片都抓；有些貼文要 threads.com 的 cookies |
| 其他網站 | △ | 交給 yt-dlp、gallery-dl 試試看；它們自己寫的支援清單很長，Magpie 沒有一個一個試過 |

每個網站會依序試好幾種下載方式，一種不行就換下一種。

## 需要登入的網站（cookies）

Instagram、Weverse 等網站要登入才看得到內容。Magpie **不會向你要密碼**，而是用你瀏覽器的登入狀態（cookies）：

1. 在電腦的 Chrome 或 Edge 安裝免費擴充功能 **Get cookies.txt LOCALLY**：
   [Chrome / Edge](https://chromewebstore.google.com/detail/cclelndahbckbenkjhflpdbgdldlbecc)、[Firefox](https://addons.mozilla.org/firefox/addon/get-cookies-txt-locally/)。
2. 用同一個瀏覽器登入該網站，點擴充功能 → **Export**。登入頁：
   [Instagram](https://www.instagram.com/)、[Threads](https://www.threads.com/)、[Weverse](https://weverse.io/)、[Facebook](https://www.facebook.com/)、[X](https://x.com/)、[TikTok](https://www.tiktok.com/)。
3. **不用改檔名**：匯出的 `www.instagram.com_cookies.txt` 這種名字就可以（檔名裡有網站名稱就認得，例如 instagram、weverse、facebook、x）。
4. 傳到 iPhone（iCloud 雲碟、AirDrop 都可以），在「檔案」app 移到 **我的 iPhone › a-Shell › Magpie › cookies**。

找不到這些連結時：在 a-Shell 打 `python ~/Documents/Magpie/app/run.py cookies`（或 `… cookies instagram`）會列出來；
電腦版按「登入用 cookies ▾」選單；需要登入、cookies 過期時，捷徑通知和 Telegram 提醒也會附上這一段的連結。

**手機不能匯出嗎？** Safari 的擴充功能看不到 HttpOnly 的 cookie，而 Instagram、Threads 的登入 cookie（sessionid）就是這種，
所以手機匯出的檔案沒有登入資訊（`doctor` 會顯示「裡面沒有登入資訊」）。請用電腦匯出。

注意：
- cookies 等於你的登入狀態，**不要傳給別人**；它只存在你的手機上，Magpie 不會上傳到任何地方。
- 過一陣子會失效。又出現「🔒 需要登入」時，重新匯出一次。
- 短時間大量下載可能讓網站暫時限制你的帳號，請適量使用。

## 設定

在 a-Shell 打 `python ~/Documents/Magpie/app/run.py config` 看全部設定；改設定例如：

```
python ~/Documents/Magpie/app/run.py config save_to=files quality=1080
```

| 設定 | 預設 | 說明 |
|---|---|---|
| `save_to` | photos | `photos` = 存進照片；`files` = 存到檔案 app（Magpie/downloads） |
| `quality` | best | 影片畫質上限：best / 1080 / 720 / 480 |
| `audio_only` | false | 只下載聲音（m4a，放在檔案 app） |
| `merge_hd` | true | 高畫質影像和聲音分開時，用 ffmpeg 合成；失敗自動改抓單一檔 |
| `keep_copy` | false | 存進照片的同時，檔案 app 也留一份 |
| `use_cookies` | true | 有 cookies 就用 |
| `auto_update` | true | 每天自動檢查新版本 |
| `post_date` | false | 打開的話，照片、影片的日期改成貼文發布的時間（照片 app 會排在當時的位置，不在最上面） |
| `skip_duplicates` | true | 同一個連結之前下載過就不再存；3 分鐘內再分享一次會重新下載 |

## 其他指令（在 a-Shell 裡）

先打 `APP=~/Documents/Magpie/app`，之後：

| 指令 | 做什麼 |
|---|---|
| `python $APP/run.py <網址>` | 直接下載（不經過捷徑） |
| `python $APP/run.py queue` | 看離線時記下的連結；`queue run` 立刻補下載；`queue clear` 清掉 |
| `python $APP/run.py doctor` | 檢查環境：下載引擎、ffmpeg、網路、cookies、Python 版本 |
| `python $APP/run.py inspect <Threads 網址>` | Threads 抓不到時，印出網頁摘要給開發者看（不印 cookies；完整網頁只存在手機的 Magpie/logs/page.html） |
| `python $APP/run.py history` | 最近下載紀錄（時間、網站、結果、檔案） |
| `python $APP/run.py telegram <bot token>` | 下載完傳 Telegram 通知（見下面）；`telegram off` 關掉 |
| `python $APP/run.py update` | 立刻更新 Magpie 和下載引擎（網站改版、突然抓不到時先試這個） |
| `python $APP/run.py done` | 手動清空待存區（Magpie/inbox） |
| `python $APP/run.py clean` | 清掉暫存（下載被中斷留下的、壞掉的設定備份）；不動下載好的檔案 |

## 下載完傳 Telegram 通知（可選）

用你自己的 Telegram bot在下載完傳一則訊息給你：
1. 在 Telegram 打開你的 bot，傳任意一句話給它。
2. 在 a-Shell（或電腦的命令列）打：`python ~/Documents/Magpie/app/run.py telegram 你的bot-token`
   會自動找到你的聊天、傳一則測試訊息。
- token 只存在這台裝置的設定檔，不會上傳到 GitHub；**不要把 token 貼到任何聊天或網頁裡**。
- 沒網路時不傳（結果一樣記在「最近下載」）。
- cookies 快過期（7 天內）、已經過期、或匯出時沒登入，也會傳 Telegram 提醒你重新匯出（同一個網站最多三天一次；Magpie 有在用時才會檢查）。

## 給其他人用

分享這個網頁給對方就好：**https://github.com/Yeep112/Magpie**。更新都由開發者發佈，大家自動拿到同一個版本。

### iPhone 第一次使用（約 3 分鐘，不用打任何指令）

1. App Store 下載 **a-Shell**（免費；注意**不是 a-Shell mini**），**打開一次**再關掉。
   （Magpie 是在你自己的手機上用 a-Shell 下載的，所以一定要裝；捷徑本身不會下載。）
2. 在 iPhone 打開捷徑連結 → 按 **加入捷徑**：
   https://www.icloud.com/shortcuts/a1ecb8bb9f4c44c88cee463e7c0e606c
3. 問你選資料夾時：點 **瀏覽** → **我的 iPhone** → 點一下 **a-Shell**（不要點進去）→ 右上角 **打開**。
   沒有問資料夾的話，加入後照下面「常見狀況」第一點自己選一次。
4. 到 YouTube 隨便一支影片按 **分享** → 選 **Magpie**。
   分享選單沒看到 Magpie：往下滑點「編輯動作」把它加進來。
5. 第一次會跳到 a-Shell **自動安裝**（要有網路，約 1～2 分鐘），裝好接著下載。
6. 跳出的「允許…？」（a-Shell、照片、檔案）都按 **允許**。
7. 看到通知「✓ 存進照片」就完成了。之後在任何 app 按分享 → Magpie 就會存進照片；有好幾張時跳出清單（全部已打勾），取消不要的就好。

常見狀況：
- 沒有問資料夾：打開「捷徑」app → Magpie 右上角「⋯」→ 點「Get file from」那一步的資料夾，照第 3 步選 a-Shell。
- 通知說「第一次使用要有網路」：連上網路再分享一次；剛剛的連結已經記下來，裝好會自動補下載。
- Instagram、Weverse 抓不到、出現「🔒 需要登入」：要放登入用的 cookies，見上面「需要登入的網站」。
- 開發者也可以直接在手機上把捷徑分享給你（捷徑 → 分享 → 拷貝 iCloud 連結），步驟一樣。

### Windows / Mac 電腦（不需要 GitHub 帳號）

1. 先裝好 Python（Windows 建議 python.org 或 Anaconda）。
2. 下載 **https://github.com/Yeep112/Magpie/archive/refs/heads/main.zip**，解壓縮到一個固定的位置（例如 文件 或 D 槽，**不要放在「下載」之後又移動**）。
3. Windows：雙擊 `Magpie.bat`（第一次會安裝下載引擎、在桌面建立 Magpie 圖示）。Mac：在 `Magpie.app` 上按右鍵 →「打開」。
4. 之後點桌面圖示就好。Magpie 每天會自己檢查新版，更新完會提示「關掉再打開」。

每個人用自己的 cookies 登入，資料都在自己的裝置上，不會傳給開發者。使用前請看 [免責聲明](#免責聲明)。

## 怎麼更新

| | 怎麼更新 |
|---|---|
| **iPhone** | 自動：有網路時每天檢查一次，有新版就自己更新（設定 `auto_update`）；從分享下載時是**回到捷徑之後**才在背景檢查，不拖慢存照片，更新好了下一次的通知會說「已自動更新到 vX」。立刻更新：**直接按 Magpie 捷徑**（不要分享東西，捷徑的「If there's no input」要選 Continue，見 [捷徑設定](docs/捷徑設定.md)），或在 a-Shell 打 `python ~/Documents/Magpie/app/run.py update`。按捷徑：下載引擎（yt-dlp、gallery-dl，用 pip 比較久）**一週才更新一次**，通知也會說捷徑本身要不要重新加入，並補下載離線時記下的連結；打 update 指令則每次都更新引擎。**下載失敗時**會先自動更新引擎再試一次（一天最多一次）。**捷徑本身不會自動更新**：捷徑有新版時 Magpie 會提醒，照「安裝」第 2 步重新加入。 |
| **電腦（開發者）** | 雙擊 `D:\Magpie\收更新.bat`：確認雲端測試 → 在電腦上再測一次 → 發佈。發佈完 `D:\Magpie` 就是新版，關掉 Magpie 視窗再打開即可。 |
| **電腦（其他人，下載 zip 的）** | 自動：Magpie 視窗打開時每天檢查一次，有新版就更新，提示「關掉再打開」。立刻更新：在 Magpie 資料夾開命令列打 `python run.py update`。 |
| **電腦（其他人，用 GitHub Desktop 的）** | Fetch / Pull 拿 main 的最新版。 |

手機和其他人只會拿到 main 上的版本，也就是開發者用 收更新.bat 發佈過、雲端和本機測試都通過的版本。詳細流程見 [發佈與更新.md](發佈與更新.md)。

## 暫存檔和清理

Magpie 自己會清，不會越用越肥：
- **下載暫存**（`Magpie/tmp`）：每次下載完就刪掉；下載被中斷留下的（例如 iPhone 把 a-Shell 關掉），下次下載時自動清掉超過 1 小時的。
- **待存照片**（`Magpie/inbox`）：捷徑存進照片後立刻清空（捷徑裡的 `rm`）。
- **給捷徑的結果**（`Magpie/notice.txt`）：只有一兩行字，每次下載都換成新的。
- **沒存進照片的**（在清單按了取消、或存照片失敗）：下次下載前移到 `Magpie/downloads/未存進照片`，不會刪，自己決定要不要留。
- **最近下載**只留 300 筆、**離線佇列**成功就拿掉。
- 想手動全部清掉：`python ~/Documents/Magpie/app/run.py clean`（不會動下載好的檔案）。

## 常見問題

- **突然抓不到某個網站**：網站常改版。先 `update`（會一起更新 yt-dlp、gallery-dl）；還是不行，把 a-Shell 畫面截圖給開發者。
- **出現「🔒 需要登入」**：照上面「cookies」做；已經有 cookies 就重新匯出一次。
- **「◷ 已記下來」**：當時沒網路或網路不穩，下次有網路時下載任何東西都會順便補抓。
- **YouTube 畫質比較低**：高畫質需要 ffmpeg 合成，合成失敗時會改抓單一檔版本（YouTube 的單一檔通常只有 360p）。電腦上沒裝 ffmpeg 時，一開始就直接抓有聲音的單一檔（不會下載兩次）。`doctor` 會顯示 ffmpeg 能不能用。

## 電腦版（Windows / Mac）

1. 用 GitHub Desktop 把 `Yeep112/Magpie` clone 到電腦（例如 `D:\Magpie`）。
2. **雙擊 `Magpie.bat`**（Mac：`Magpie.command`）。
   第一次會安裝下載引擎（要網路，約 1 分鐘），並在**桌面和開始選單建立 Magpie 圖示**；之後直接點圖示打開就好。
3. 複製網址 → 打開 Magpie（剪貼簿裡的網址會自動填好）→ 按 **下載**。
   **一次很多個**：網址可以一直按「貼上」接在後面（或貼一整段有很多網址的文字），按一次「下載」全部下載。
   檔案存在 **文件 › Magpie › downloads › 網站名稱**，按「開啟下載資料夾」就看得到。

**釘選到工作列**：Magpie 開著的時候，在工作列的 Magpie 圖示按右鍵 →「釘選到工作列」。
（或在開始選單找到 Magpie 按右鍵 →「釘選到工作列」。Windows 不讓程式自己釘選，要手動按一次。）
**工作列右鍵選單**：在工作列的 Magpie 圖示按右鍵，可以直接「下載剪貼簿裡的網址」「補下載離線連結」「最近下載」「開啟下載資料夾」。

**Mac**：雙擊 `Magpie.app`（第一次可能要按右鍵 →「打開」）。把它拖進 Dock 就能固定在 Dock 上。

視窗裡還有：最近下載、畫質選擇、只要聲音、補下載離線連結、更新下載引擎、登入用 cookies 資料夾（電腦上可以直接把匯出的 cookies 存到這裡）。
**沒網路時按下載**：連結會記進離線佇列；視窗開著時每 60 秒看一次網路，連上就自動補下載（同一次連線失敗的不會一直重試，按「補下載離線連結」可以再試）。
圖示不見了：在 `D:\Magpie` 開命令列打 `python run.py desktop` 重新建立。

## 免責聲明

- Magpie 是給個人備份、離線觀看用的工具；下載內容的著作權屬於原作者或權利人。
- 使用者必須自行確認自己有權下載、保存該內容，並遵守各網站的服務條款與所在地的著作權法；不得用於散布、轉售、重新上傳或其他侵害他人權利的用途。
- 本軟體依「現狀」提供，不提供任何擔保（見 [LICENSE](LICENSE)）。因使用本軟體產生的任何著作權爭議、帳號被限制或停權、資料遺失或其他損害，一概由使用者自行負責，與開發者無關。
- 本軟體與 Instagram、Facebook、Threads、Weverse、YouTube、Pinterest、X、TikTok 等平台沒有任何關係，也沒有獲得它們的授權或背書。

完整中英文版：[DISCLAIMER.md](DISCLAIMER.md)。授權：MIT。

---

開發者文件：[docs/README.md](docs/README.md)　｜　發佈流程：[發佈與更新.md](發佈與更新.md)
