"""讀寫 JSON 檔：一律 UTF-8；寫的時候先寫暫存檔再換名字，寫到一半斷掉也不會把舊檔弄壞。"""
import json
import os
from pathlib import Path


def read(path, default):
    path = Path(path)
    if not path.exists():
        return default
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        # 檔案壞了：留一份 .broken 給人看，回傳預設值，程式照常跑
        try:
            path.replace(path.with_suffix(path.suffix + ".broken"))
        except OSError:
            pass
        return default


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)
