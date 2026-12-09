# AGENTS.md

給所有 AI 程式助手（Claude、Codex、Copilot…）的規則和 `CLAUDE.md` 相同，請先讀 [CLAUDE.md](CLAUDE.md)，
再讀 [docs/worklog.md](docs/worklog.md) 和 [docs/README.md](docs/README.md)。

重點：
- 只推 `pending` 分支，雲端測試全過才算完成；不推 main、不按 Merge。
- 不把 cookies、設定、下載的檔案放進 repo；不向使用者要密碼。
- 不讓遠端回應決定要執行的動作。
- Python 3.9 相容；文字檔一律 UTF-8；介面訊息用繁體中文。
- 測試：`python -m unittest discover -s tests -t .`
