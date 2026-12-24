# AGENTS.md

給所有 AI 程式助手（Claude、Codex、Copilot…）的規則和 `CLAUDE.md` 相同，請先讀 [CLAUDE.md](CLAUDE.md)，
再讀 [docs/worklog.md](docs/worklog.md) 和 [docs/README.md](docs/README.md)。

重點：
- 只推 `pending` 分支，雲端測試全過才算完成；不推 main、不按 Merge。
- 不把 cookies、設定、下載的檔案放進 repo；不向使用者要密碼。
- 不讓遠端回應決定要執行的動作。
- Python 3.9 相容；文字檔一律 UTF-8；介面訊息用繁體中文。
- 測試只能寫在暫存資料夾，用完刪掉（`tests/test_zz_cleanup.py` 會檢查）；程式產生的暫存放在 `Magpie/tmp`，由 `core.cleanup_tmp()` 清。
- 收更新兩種收法（Yeep Hub、資料夾雙擊收更新.bat）都要能用，用 `.git/yeep-receive.json` 互相提醒（詳見 CLAUDE.md）。
- 推 pending 之前跑 `python tools/prepush.py`（收過的版號不要再推；詳見 CLAUDE.md）。
- 改到更新流程要同時更新 `發佈與更新.md`、README「怎麼更新」、`docs/worklog.md`、release.json。
- 測試：`python -m unittest discover -s tests -t .`
- 好幾個對話同時改：先推 `claim/<版本>` 佔版本號、`pending` 只往上疊不覆蓋、開工寫進 `docs/worklog.md` 最上面的「進行中」——詳見 CLAUDE.md「好幾個對話同時更新」。
- 文字輸入框點進去游標放最後；「展開／收起」整列都能點（CLAUDE.md 共用的固定規則）。
- **會涉及使用者隱私的改動**：先在對話寫「這樣做會涉及我的隱私」，再三確認（至少兩次）；沒有明確同意就略過不做；修改時用自己編的測試檔測、用完刪掉（詳見 CLAUDE.md 那一節）。
