
import os as _os

_os.environ.setdefault("YEEP_NO_GH_TOKEN", "1")      # 測試不借用這台電腦的 GitHub 登入（v0.5.4）
_os.environ.pop("YEEP_RECEIVE_BY", None)                  # 收更新的紀錄：測試一律當成「資料夾」
