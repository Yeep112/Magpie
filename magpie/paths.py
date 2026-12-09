"""Magpie 的資料夾。

iPhone（a-Shell）：~/Documents/Magpie，在「檔案」app 裡是「我的 iPhone › a-Shell › Magpie」。
電腦：使用者的 Documents/Magpie。可以用環境變數 MAGPIE_HOME 改位置（測試也用這個）。

Magpie/
  app/         程式本身（install.py、magpie update 會放在這裡）
  inbox/       下載好、等「Magpie Save」捷徑存進照片的檔案
  downloads/   存到「檔案」的檔案（依網站分資料夾）
  cookies/     登入用的 cookies（instagram.txt、weverse.txt…），只放在你的裝置上
  config.json  設定
  queue.json   離線時先記下來、等有網路再下載的連結
  last_run.json  最近一次下載的結果（捷徑和除錯用）
  logs/
"""
import os
import platform
import sys
from pathlib import Path


def is_ios():
    """在 iPhone / iPad 上（a-Shell）執行？"""
    if sys.platform == "ios":                       # Python 3.13 起的正式名稱
        return True
    machine = platform.machine() or ""
    return sys.platform == "darwin" and machine.startswith(("iPhone", "iPad", "iPod"))


def home():
    env = os.environ.get("MAGPIE_HOME")
    if env:
        return Path(env)
    return Path.home() / "Documents" / "Magpie"


def sub(name):
    p = home() / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def inbox():
    return sub("inbox")


def downloads():
    return sub("downloads")


def cookies_dir():
    return sub("cookies")


def logs_dir():
    return sub("logs")


def tmp_dir():
    return sub("tmp")


def app_dir():
    return home() / "app"


def config_file():
    return home() / "config.json"


def queue_file():
    return home() / "queue.json"


def last_run_file():
    return home() / "last_run.json"
