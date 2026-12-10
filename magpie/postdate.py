"""把下載的照片、影片標上「貼文發布的時間」，照片 app 才會排在當時的位置，而不是下載的那一天。

- JPEG：沒有 EXIF 的（社群網站幾乎都把 EXIF 拿掉了）補一段只有日期的 EXIF（DateTimeOriginal）。
  已經有 EXIF 的不動（原本的拍攝時間比貼文時間更準）。
- MP4 / MOV：用 ffmpeg 不重新編碼、只改 creation_time（iPhone 用 a-Shell 內建的 ffmpeg）；沒有 ffmpeg 就跳過。
- 其他格式（PNG、WEBP…）：只改檔案的修改時間。
只用標準函式庫；失敗一律不影響下載（檔案原樣保留）。
"""
import os
import struct
import time
from pathlib import Path

VIDEO_EXTS = (".mp4", ".mov", ".m4v")


def _exif_block(when):
    """一段最小的 EXIF（APP1）：IFD0 的 DateTime + Exif IFD 的 DateTimeOriginal、DateTimeDigitized。"""
    stamp = time.strftime("%Y:%m:%d %H:%M:%S", time.localtime(when)).encode("ascii") + b"\0"   # 20 bytes
    # TIFF 標頭（little-endian）
    ifd0_off = 8
    ifd0_entries = 2
    ifd0_size = 2 + ifd0_entries * 12 + 4
    exif_off = ifd0_off + ifd0_size
    exif_entries = 2
    exif_size = 2 + exif_entries * 12 + 4
    data_off = exif_off + exif_size            # 三個日期字串放在後面
    tiff = b"II*\0" + struct.pack("<I", ifd0_off)
    tiff += struct.pack("<H", ifd0_entries)
    tiff += struct.pack("<HHII", 0x0132, 2, 20, data_off)            # DateTime
    tiff += struct.pack("<HHII", 0x8769, 4, 1, exif_off)             # Exif IFD pointer
    tiff += struct.pack("<I", 0)
    tiff += struct.pack("<H", exif_entries)
    tiff += struct.pack("<HHII", 0x9003, 2, 20, data_off + 20)       # DateTimeOriginal
    tiff += struct.pack("<HHII", 0x9004, 2, 20, data_off + 40)       # DateTimeDigitized
    tiff += struct.pack("<I", 0)
    tiff += stamp * 3
    payload = b"Exif\0\0" + tiff
    return b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload


def _has_exif(data):
    """JPEG 開頭的區段裡有沒有 EXIF（APP1 + "Exif"）。"""
    i = 2
    while i + 4 <= len(data) and data[i] == 0xFF:
        marker = data[i + 1]
        if marker in (0xDA, 0xD9):                 # 影像資料開始 / 結束
            return False
        size = struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\0\0":
            return True
        i += 2 + size
    return False


def stamp_jpeg(path, when):
    """沒有 EXIF 的 JPEG 補上日期。回傳 True = 有寫。"""
    p = Path(path)
    data = p.read_bytes()
    if not data.startswith(b"\xff\xd8") or _has_exif(data):
        return False
    insert = 2
    if data[2:4] == b"\xff\xe0":                    # JFIF 的 APP0 放在最前面比較正規
        insert = 4 + struct.unpack(">H", data[4:6])[0]
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_bytes(data[:insert] + _exif_block(when) + data[insert:])
    os.replace(str(tmp), str(p))
    return True


def stamp_video(path, when, run):
    """ffmpeg 只改 creation_time（-c copy，不重新編碼）。回傳 True = 有寫。"""
    p = Path(path)
    out = p.with_name(p.stem + ".dated" + p.suffix)
    iso = time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime(when))
    code = run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(p), "-map", "0", "-c", "copy",
                "-metadata", f"creation_time={iso}", "-movflags", "+faststart", str(out)])
    if code == 0 and out.is_file() and out.stat().st_size > 0:
        os.replace(str(out), str(p))
        return True
    try:
        out.unlink()
    except OSError:
        pass
    return False


def stamp(path, when, run=None):
    """把檔案標上貼文時間（when = Unix 時間）。不會丟例外；回傳 True = 檔案內容有寫進日期。"""
    if not when or when <= 0:
        return False
    p = Path(path)
    wrote = False
    try:
        ext = p.suffix.lower()
        if ext in (".jpg", ".jpeg"):
            wrote = stamp_jpeg(p, when)
        elif ext in VIDEO_EXTS and run is not None:
            wrote = stamp_video(p, when, run)
    except Exception:
        wrote = False
    try:
        os.utime(str(p), (when, when))
    except OSError:
        pass
    return wrote


def parse_date(value):
    """各引擎給的日期（Unix 時間、"20261210"、datetime）→ Unix 時間；看不懂回傳 0。"""
    if not value:
        return 0
    if isinstance(value, (int, float)):
        return float(value) if value > 0 else 0
    if hasattr(value, "timestamp"):
        try:
            return float(value.timestamp())
        except (OverflowError, OSError, ValueError):
            return 0
    s = str(value).strip()
    for fmt in ("%Y%m%d", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return time.mktime(time.strptime(s[:len(time.strftime(fmt, time.localtime(0)))], fmt))
        except ValueError:
            continue
    return 0
