"""推 pending 之前的檢查（使用者 2026-12-14：收過的版號不要再推、pending 只疊不蓋）。Claude 每次推 pending 之前跑：

    python tools/prepush.py            # 先 git fetch，再檢查；有問題印 ✗、回傳 1（不要推）

內容在 yeep-core 的 `prepush`（Magpie 不用 yeep-core：整份複製在 tools/prepush_core.py，改的話先改 yeep-core 再整份複製）：版本號（release.json）要比 GitHub 上 main 的新、要接在 GitHub 上最新的 pending 和 main 後面。
只讀 git，不改任何東西。
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("_yeep_prepush", os.path.join(ROOT, "tools", "prepush_core.py"))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)


def main(argv=None):
    return P.main(ROOT, argv)


if __name__ == "__main__":
    sys.exit(main())
