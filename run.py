"""Magpie 的進入點：python run.py <網址>   （說明：python run.py help）

a-Shell 和捷徑都呼叫這個檔案，不需要先安裝成套件。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from magpie.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
