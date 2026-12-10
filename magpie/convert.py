"""照片 app 不收的格式，先轉成收得下的再存（使用者要「全部都放進照片」）。

- 影片（webm、mkv）→ mp4：先試 iPhone 的硬體編碼（h264_videotoolbox），再試 libx264，最後試只換容器（-c:v copy）。
- 圖片（avif、bmp）→ jpg。
- 純聲音（m4a、mp3…）照片 app 收不了，維持放在「檔案」app。
用 ffmpeg（iPhone 是 a-Shell 內建的）；轉不成功就維持原本的檔案（放到「檔案」app），不會讓下載失敗。只用標準函式庫。
"""
from pathlib import Path

from . import media

VIDEO_IN = (".webm", ".mkv")
IMAGE_IN = (".avif", ".bmp")

_VIDEO_TRIES = (
    ["-c:v", "h264_videotoolbox", "-b:v", "6M", "-c:a", "aac", "-b:a", "192k"],
    ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k"],
    ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k"],
)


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
    for extra in tries:
        args = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(src)] + extra
        if ext in VIDEO_IN:
            args += ["-movflags", "+faststart"]
        code = run(args + [str(out)])
        if code == 0 and out.is_file() and out.stat().st_size > 0:
            try:
                src.unlink()
            except OSError:
                pass
            if log:
                log(f"  {what}（照片 app 才收得下）")
            return out
        try:
            out.unlink()
        except OSError:
            pass
    if log:
        log(f"  {what}沒成功，這個檔案放在「檔案」app")
    return src
