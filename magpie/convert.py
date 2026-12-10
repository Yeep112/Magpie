"""照片 app 不收的格式，先轉成收得下的再存（使用者要「全部都放進照片」）。

- 影片（webm、mkv）→ mp4：先試 iPhone 的硬體編碼（h264_videotoolbox），再試 libx264，最後試只換容器（-c:v copy）。
- 圖片（avif、bmp）→ jpg。
- 純聲音（m4a、mp3…）照片 app 收不了，維持放在「檔案」app。
用 ffmpeg（iPhone 是 a-Shell 內建的）；轉不成功就維持原本的檔案（放到「檔案」app），不會讓下載失敗。只用標準函式庫。
"""
import os
import threading
import time
from pathlib import Path

from . import media

VIDEO_IN = (".webm", ".mkv")
IMAGE_IN = (".avif", ".bmp")

_VIDEO_TRIES = (
    ["-c:v", "h264_videotoolbox", "-b:v", "6M", "-c:a", "aac", "-b:a", "192k"],
    ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k"],
    ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k"],
)


def probe_duration(src, run):
    """影片長度（秒）：用 ffprobe 把長度寫進暫存檔再讀；拿不到回傳 0（只顯示轉了多少，不顯示百分比）。"""
    out = Path(src).with_name(Path(src).name + ".duration.txt")
    try:
        code = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                   stdout_path=str(out))
        if code == 0 and out.is_file():
            return float(out.read_text(encoding="utf-8").strip().splitlines()[0])
    except (TypeError, ValueError, IndexError, OSError):
        pass                                       # 測試的假 run 不收 stdout_path、ffprobe 沒有、讀不懂
    finally:
        try:
            out.unlink()
        except OSError:
            pass
    return 0


def _clock(seconds):
    seconds = int(max(0, seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def read_progress(path):
    """ffmpeg -progress 寫的檔案 → 已經轉好的秒數（最後一個 out_time_us / out_time_ms）。"""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    value = 0
    for line in text.splitlines():
        if line.startswith(("out_time_us=", "out_time_ms=")):     # 兩個都是微秒（ffmpeg 的 out_time_ms 名稱寫錯）
            try:
                value = int(line.split("=", 1)[1]) / 1_000_000
            except ValueError:
                pass
    return value


class _Progress:
    """背景每 2 秒讀一次 ffmpeg 的進度檔，印「轉檔中 35%（1:10 / 3:20）」。"""

    def __init__(self, path, total, log, every=2.0):
        self.path, self.total, self.log, self.every = path, total, log, every
        self._stop = threading.Event()
        self._last = -1
        self.thread = threading.Thread(target=self._loop, daemon=True)

    def _loop(self):
        while not self._stop.wait(self.every):
            self.tick()

    def tick(self):
        done = read_progress(self.path)
        if done <= 0 or int(done) == self._last:
            return
        self._last = int(done)
        if self.total > 0:
            pct = min(99, int(done * 100 / self.total))
            self.log(f"  轉檔中 {pct}%（{_clock(done)} / {_clock(self.total)}）")
        else:
            self.log(f"  轉檔中（已轉 {_clock(done)}）")

    def __enter__(self):
        if self.log:
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        if self.thread.is_alive():
            self.thread.join(timeout=3)
        try:
            os.remove(self.path)
        except OSError:
            pass
        return False


def needs_convert(path):
    return Path(path).suffix.lower() in VIDEO_IN + IMAGE_IN


def to_photos_format(path, run, log=None):
    """轉成照片 app 收得下的格式；成功回傳新檔案的路徑（原檔刪掉），失敗回傳原本的路徑。"""
    src = Path(path)
    ext = src.suffix.lower()
    if ext in VIDEO_IN:
        out = src.with_suffix(".mp4")
        tries = _VIDEO_TRIES
        what = "影片轉成 mp4"
    elif ext in IMAGE_IN:
        out = src.with_suffix(".jpg")
        tries = (["-q:v", "2"],)
        what = "圖片轉成 jpg"
    else:
        return src
    out = media.unique_path(src.parent, out.name)
    total = probe_duration(src, run) if ext in VIDEO_IN else 0
    if ext in VIDEO_IN and log:
        log(f"  照片 app 不收 {ext}：轉成 mp4" + (f"（影片 {_clock(total)}，長影片要等一下）" if total else "（長影片要等一下）"))
    started = time.time()
    for extra in tries:
        args = ["ffmpeg", "-loglevel", "error", "-nostats", "-y", "-i", str(src)] + extra
        prog = str(src.with_name(src.name + ".progress.txt"))
        if ext in VIDEO_IN:
            args += ["-movflags", "+faststart", "-progress", prog]
        with _Progress(prog, total, log if ext in VIDEO_IN else None):
            code = run(args + [str(out)])
        if code == 0 and out.is_file() and out.stat().st_size > 0:
            try:
                src.unlink()
            except OSError:
                pass
            if log:
                took = time.time() - started
                log(f"  {what}完成（花了 {_clock(took)}）")
            return out
        try:
            out.unlink()
        except OSError:
            pass
    if log:
        log(f"  {what}沒成功，這個檔案放在「檔案」app")
    return src
