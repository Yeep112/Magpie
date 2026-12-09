"""檔案類型、檔名整理。"""
import re
import unicodedata
from pathlib import Path

# 「照片」app 收得下的格式；其他（webm、mkv、m4a…）放到「檔案」app
PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".heic", ".heif", ".webp",
              ".mp4", ".mov", ".m4v"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
AUDIO_EXTS = {".m4a", ".mp3", ".aac", ".opus", ".ogg", ".wav", ".flac"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".heic", ".heif", ".webp", ".avif", ".bmp"}

# 下載中途的暫存檔、說明檔：不算下載結果
_JUNK_SUFFIXES = (".part", ".ytdl", ".tmp", ".json", ".description", ".temp")
_JUNK_RE = re.compile(r"\.part(-Frag\d+)?$|\.f\d+\.\w+\.part$", re.IGNORECASE)

_BAD_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f\x7f]')


def photo_ok(path):
    return Path(path).suffix.lower() in PHOTO_EXTS


def is_media(path):
    p = Path(path)
    name = p.name.lower()
    if name.startswith("."):
        return False
    if name.endswith(_JUNK_SUFFIXES) or _JUNK_RE.search(name):
        return False
    return p.suffix.lower() in (VIDEO_EXTS | AUDIO_EXTS | IMAGE_EXTS)


def clean_name(text, max_len=60):
    """把標題變成安全的檔名：拿掉檔案系統不收的字元，中文、韓文、日文、emoji 照留；太長就截短。"""
    s = unicodedata.normalize("NFC", str(text or ""))
    s = _BAD_CHARS.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip(" .")
    if len(s) > max_len:
        s = s[:max_len].rstrip(" .")
    return s or "magpie"


def unique_path(folder, name):
    """folder/name 已經有檔案時改成 name (2).ext、name (3).ext…"""
    folder = Path(folder)
    target = folder / name
    if not target.exists():
        return target
    stem, suffix = Path(name).stem, Path(name).suffix
    n = 2
    while True:
        cand = folder / f"{stem} ({n}){suffix}"
        if not cand.exists():
            return cand
        n += 1


def new_files(folder, before=()):
    """folder 裡（含子資料夾）新出現的媒體檔，依檔名排序。"""
    before = {Path(p) for p in before}
    out = [p for p in Path(folder).rglob("*") if p.is_file() and p not in before and is_media(p)]
    return sorted(out)
