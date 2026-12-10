"""v0.5.0：照片日期改成貼文時間、重複下載提醒、cookies 快過期用 Telegram 提醒、電腦版一次貼很多網址。"""
import io
import os
import struct
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.helpers import TempHome
from tests.test_core_cli import OnPhone

from magpie import cli, config, core, history, notify, paths, postdate, shortcut, sites
from magpie.engines import Download

WHEN = time.mktime((2025, 3, 4, 5, 6, 7, 0, 0, -1))
JPEG = b"\xff\xd8" + b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\0\x01\x01\0\0\x01\0\x01\0\0" + b"\xff\xd9"


def exif_date(data):
    i = data.find(b"Exif\0\0")
    return data[i:].split(b"\0")[0] if i < 0 else data[data.find(b"2025:"):data.find(b"2025:") + 19]


class PostDateTest(TempHome):
    def test_jpeg_gets_exif_date(self):
        p = self.home / "a.jpg"
        p.write_bytes(JPEG)
        self.assertTrue(postdate.stamp(p, WHEN))
        data = p.read_bytes()
        self.assertTrue(data.startswith(b"\xff\xd8\xff\xe0"))                    # JFIF 還在最前面
        self.assertIn(b"Exif\0\0", data)
        self.assertEqual(data.count(b"2025:03:04 05:06:07"), 3)
        self.assertTrue(data.endswith(b"\xff\xd9"))
        self.assertAlmostEqual(p.stat().st_mtime, WHEN, delta=2)
        self.assertFalse(postdate.stamp_jpeg(p, WHEN + 99999))                   # 已經有 EXIF 不動

    def test_video_uses_ffmpeg_copy(self):
        p = self.home / "v.mp4"
        p.write_bytes(b"old")
        seen = []

        def run(args):
            seen.append(args)
            Path(args[-1]).write_bytes(b"new")
            return 0
        self.assertTrue(postdate.stamp(p, WHEN, run=run))
        self.assertEqual(p.read_bytes(), b"new")
        self.assertIn("-c", seen[0])
        self.assertIn("copy", seen[0])
        self.assertTrue(any(a.startswith("creation_time=2025-03-0") for a in seen[0]))

    def test_video_failure_keeps_original(self):
        p = self.home / "v.mp4"
        p.write_bytes(b"old")
        self.assertFalse(postdate.stamp(p, WHEN, run=lambda args: 127))
        self.assertEqual(p.read_bytes(), b"old")
        self.assertEqual([x.name for x in self.home.iterdir()], ["v.mp4"])      # 不留暫存檔
        self.assertAlmostEqual(p.stat().st_mtime, WHEN, delta=2)                  # 修改時間還是改了

    def test_unknown_date_does_nothing(self):
        p = self.home / "a.jpg"
        p.write_bytes(JPEG)
        self.assertFalse(postdate.stamp(p, 0))
        self.assertEqual(p.read_bytes(), JPEG)

    def test_parse_date(self):
        self.assertEqual(postdate.parse_date(1700000000), 1700000000.0)
        self.assertEqual(postdate.parse_date("20250304"), time.mktime((2025, 3, 4, 0, 0, 0, 0, 0, -1)))
        self.assertEqual(postdate.parse_date("garbage"), 0)
        self.assertEqual(postdate.parse_date(None), 0)


class DatedEngine:
    NAME = "gallerydl"

    def __init__(self, date):
        self.date = date
        self.calls = 0

    def available(self):
        return True, "test"

    def download(self, job):
        self.calls += 1
        p = Path(job.workdir) / f"pic{self.calls}.jpg"
        p.write_bytes(JPEG)
        return [Download(path=p, date=self.date)]


def online():
    return True


class GrabDateAndDuplicateTest(OnPhone):
    def grab(self, url, engine, version=2):
        with mock.patch("magpie.cli._open_url"), mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cli.cmd_grab([url], shortcut_version=version, is_online=online, engines={"gallerydl": engine})
        return code, buf.getvalue()

    def test_saved_file_has_post_date_when_turned_on(self):
        config.save(config.set_values(config.load(), ["post_date=true"]))
        self.grab("https://www.instagram.com/p/abc/", DatedEngine(WHEN))
        f = next(paths.inbox().iterdir())
        self.assertIn(b"2025:03:04", f.read_bytes())
        self.assertAlmostEqual(f.stat().st_mtime, WHEN, delta=2)

    def test_post_date_off_by_default(self):
        """使用者要下載的東西在圖庫最上面馬上看得到：預設不改日期。"""
        self.assertFalse(config.load()["post_date"])
        self.grab("https://www.instagram.com/p/abc/", DatedEngine(WHEN))
        self.assertNotIn(b"Exif", next(paths.inbox().iterdir()).read_bytes())

    def test_duplicate_skipped_then_forced_by_sharing_again(self):
        eng = DatedEngine(0)
        self.grab("https://www.instagram.com/p/abc/?igsh=111", eng)
        self.assertEqual(eng.calls, 1)
        code, out = self.grab("https://instagram.com/p/abc?igsh=222", eng)       # 同一篇，追蹤參數不同
        self.assertEqual(eng.calls, 1)
        self.assertEqual(code, 0)
        self.assertIn("之前下載過了", out)
        self.assertIn("之前下載過了", shortcut.notice_file().read_text(encoding="utf-8"))
        self.grab("https://www.instagram.com/p/abc/", eng)                        # 3 分鐘內再分享：真的要
        self.assertEqual(eng.calls, 2)
        self.assertEqual(len([h for h in history.load() if h["status"] == "duplicate"]), 0)   # 不記進最近下載

    def test_duplicate_check_can_be_off(self):
        config.save(config.set_values(config.load(), ["skip_duplicates=false"]))
        eng = DatedEngine(0)
        self.grab("https://www.instagram.com/p/zz/", eng)
        self.grab("https://www.instagram.com/p/zz/?igsh=9", eng)
        self.assertEqual(eng.calls, 2)

    def test_window_expires(self):
        eng = DatedEngine(0)
        self.grab("https://x.com/a/status/1", eng)
        self.assertIsNotNone(history.duplicate_of("https://x.com/a/status/1", now=1000))
        self.assertIsNotNone(history.duplicate_of("https://x.com/a/status/1", now=1000 + history.DUP_WINDOW + 5))


class SameContentTest(OnPhone):
    def grab(self, url, engine):
        with mock.patch("magpie.cli._open_url"), mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.cmd_grab([url], shortcut_version=2, is_online=online, engines={"gallerydl": engine})
        return buf.getvalue()

    def test_same_picture_from_another_link_not_saved_again(self):
        eng = DatedEngine(0)                                   # 每次都下載同樣內容的 JPEG
        self.grab("https://www.instagram.com/p/one/", eng)
        self.assertEqual(len(list(paths.inbox().iterdir())), 1)
        core.finish_inbox()                                    # 捷徑存完照片、清空 inbox
        out = self.grab("https://www.instagram.com/p/two/", eng)   # 不同連結、同一張圖
        self.assertEqual(eng.calls, 2)
        self.assertEqual(list(paths.inbox().iterdir()), [])
        self.assertTrue((paths.downloads() / cli.SAME_DIR).is_dir())
        self.assertIn("內容一樣", out)
        notice = shortcut.notice_file().read_text(encoding="utf-8")
        self.assertIn("一模一樣", notice)

    def test_forced_share_saves_anyway(self):
        eng = DatedEngine(0)
        self.grab("https://www.instagram.com/p/one/", eng)
        core.finish_inbox()
        self.grab("https://www.instagram.com/p/one/", eng)     # 被說下載過了
        self.grab("https://www.instagram.com/p/one/", eng)     # 3 分鐘內再分享：一定存
        self.assertEqual(len(list(paths.inbox().iterdir())), 1)

    def test_history_keeps_hashes(self):
        self.grab("https://www.instagram.com/p/one/", DatedEngine(0))
        self.assertEqual(len(history.known_hashes()), 1)


class ConvertTest(TempHome):
    def test_webm_converted_to_mp4(self):
        from magpie import convert
        src = self.home / "clip.webm"
        src.write_bytes(b"webm")
        tried = []

        def run(args):
            tried.append(args)
            if "libx264" in args:                                  # 硬體編碼失敗、libx264 成功
                Path(args[-1]).write_bytes(b"mp4")
                return 0
            return 1
        out = convert.to_photos_format(src, run)
        self.assertEqual(out.suffix, ".mp4")
        self.assertFalse(src.exists())
        self.assertIn("h264_videotoolbox", tried[0])
        self.assertEqual(len(tried), 2)

    def test_all_fail_keeps_original(self):
        from magpie import convert
        src = self.home / "clip.mkv"
        src.write_bytes(b"x")
        self.assertEqual(convert.to_photos_format(src, lambda a: 1), src)
        self.assertEqual([p.name for p in self.home.iterdir()], ["clip.mkv"])

    def test_progress_messages(self):
        from magpie import convert
        prog = self.home / "p.txt"
        prog.write_text("frame=10\nout_time_us=70000000\nprogress=continue\n", encoding="utf-8")
        self.assertEqual(convert.read_progress(prog), 70.0)
        said = []
        p = convert._Progress(str(prog), 200, said.append)
        p.tick()
        p.tick()                                                   # 沒變就不重複印
        self.assertEqual(said, ["  轉檔中 35%（1:10 / 3:20）"])
        p2 = convert._Progress(str(prog), 0, said.append)
        p2.tick()
        self.assertEqual(said[-1], "  轉檔中（已轉 1:10）")

    def test_probe_duration(self):
        from magpie import convert
        src = self.home / "v.webm"
        src.write_bytes(b"x")

        def run(args, stdout_path=None):
            Path(stdout_path).write_text("123.4\n", encoding="utf-8")
            return 0
        self.assertEqual(convert.probe_duration(src, run), 123.4)
        self.assertEqual(convert.probe_duration(src, lambda a: 0), 0)            # 不收 stdout_path 的 run
        self.assertEqual(sorted(x.name for x in self.home.iterdir()), ["v.webm"])  # 暫存檔都清掉

    def test_conversion_shows_progress(self):
        from magpie import convert
        src = self.home / "long.mkv"
        src.write_bytes(b"x")
        said = []

        def run(args, stdout_path=None):
            if stdout_path:
                Path(stdout_path).write_text("200\n", encoding="utf-8")
                return 0
            prog = args[args.index("-progress") + 1]
            Path(prog).write_text("out_time_us=100000000\n", encoding="utf-8")
            time.sleep(0.15)
            Path(args[-1]).write_bytes(b"mp4")
            return 0
        orig = convert._Progress.__init__

        def fast(self, path, total, log, every=2.0):
            orig(self, path, total, log, every=0.05)
        with mock.patch.object(convert._Progress, "__init__", fast):
            out = convert.to_photos_format(src, run, said.append)
        self.assertEqual(out.suffix, ".mp4")
        self.assertTrue(any("影片 3:20" in x for x in said))
        self.assertTrue(any("轉檔中 50%" in x for x in said))
        self.assertTrue(any("完成" in x for x in said))
        self.assertEqual(sorted(x.name for x in self.home.iterdir()), ["long.mp4"])

    def test_audio_untouched(self):
        from magpie import convert
        self.assertFalse(convert.needs_convert("a.m4a"))
        self.assertTrue(convert.needs_convert("a.avif"))


class WebmToPhotosTest(OnPhone):
    def test_webm_ends_up_in_inbox(self):
        class WebmEngine(DatedEngine):
            def download(self, job):
                p = Path(job.workdir) / "v.webm"
                p.write_bytes(b"webm")
                return [Download(path=p)]

        def run(args):
            if args[0] == "ffmpeg" and args[-1].endswith(".mp4"):
                Path(args[-1]).write_bytes(b"mp4")
                return 0
            return 1
        with mock.patch("magpie.engines.default_runner", run), mock.patch("magpie.cli._open_url"), \
                mock.patch("magpie.updater.maybe_auto_update", return_value=None), mock.patch("sys.stdout"):
            cli.cmd_grab(["https://www.instagram.com/p/w/"], shortcut_version=2, is_online=online,
                         engines={"gallerydl": WebmEngine(0)})
        names = [p.suffix for p in paths.inbox().iterdir()]
        self.assertEqual(names, [".mp4"])


class CanonicalTest(unittest.TestCase):
    def test_canonical(self):
        c = sites.canonical
        self.assertEqual(c("https://www.instagram.com/p/abc/?igsh=1"), c("https://instagram.com/p/abc"))
        self.assertEqual(c("https://youtu.be/ID1?si=x"), c("https://www.youtube.com/watch?v=ID1&t=9"))
        self.assertEqual(c("https://youtube.com/shorts/ID1"), "youtube/ID1")
        self.assertEqual(c("https://www.threads.net/@a/post/X"), c("https://www.threads.com/@a/post/X?xmt=1"))
        self.assertNotEqual(c("https://instagram.com/p/abc"), c("https://instagram.com/p/abd"))


class CookieReminderTest(TempHome):
    def test_telegram_reminder_once_per_three_days(self):
        p = paths.cookies_dir() / "instagram.txt"
        now = 2_000_000_000
        p.write_text(f".instagram.com\tTRUE\t/\tTRUE\t{now + 2 * 86400}\tsessionid\tSECRET\n", encoding="utf-8")
        cfg = config.set_values(config.load(), ["telegram_token=T", "telegram_chat_id=1"])
        sent = []
        sender = lambda c, text: sent.append(text) or True                        # noqa: E731
        self.assertEqual(len(notify.remind_cookies(cfg, now=now, sender=sender)), 1)
        self.assertIn("再 2 天過期", sent[0])
        self.assertNotIn("SECRET", sent[0])
        self.assertEqual(notify.remind_cookies(cfg, now=now + 3600, sender=sender), [])
        self.assertEqual(len(notify.remind_cookies(cfg, now=now + 4 * 86400, sender=sender)), 1)   # 三天後再提醒
        self.assertEqual(notify.remind_cookies(config.load(), now=now, sender=sender), [])         # 沒設 Telegram

    def test_no_reminder_when_fine(self):
        p = paths.cookies_dir() / "instagram.txt"
        p.write_text(f".instagram.com\tTRUE\t/\tTRUE\t{int(time.time()) + 90 * 86400}\tsessionid\tS\n", encoding="utf-8")
        cfg = config.set_values(config.load(), ["telegram_token=T", "telegram_chat_id=1"])
        self.assertEqual(notify.remind_cookies(cfg, sender=lambda c, t: True), [])


class EngineDateTest(TempHome):
    def test_threads_taken_at(self):
        import json
        from magpie.engines import threads
        page = '<script type="application/json">' + json.dumps(
            {"a": [{"code": "XYZ", "taken_at": 1733800000, "image_versions2": {"candidates": [{"url": "u"}]}}]}) + "</script>"
        self.assertEqual(threads.find_taken_at(page, "XYZ"), 1733800000.0)
        self.assertEqual(threads.find_taken_at(page, "NOPE"), 0)

    def test_threads_embed_date(self):
        from magpie.engines import threads
        import datetime
        want = datetime.datetime(2026, 12, 9, 3, 4, 5, tzinfo=datetime.timezone.utc).timestamp()
        self.assertEqual(threads.find_embed_date('<time class="x" datetime="2026-12-09T03:04:05.000Z">'), want)
        self.assertEqual(threads.find_embed_date('<time datetime="2026-12-09T11:04:05+08:00">'), want)
        self.assertEqual(threads.find_embed_date('{"taken_at": 1733800000}'), 1733800000.0)
        self.assertEqual(threads.find_embed_date("<div>沒有時間</div>"), 0)

    def test_gallerydl_sets_mtime_postprocessor(self):
        try:
            from gallery_dl import config as gconfig
        except ImportError:
            self.skipTest("沒裝 gallery-dl（雲端測試會裝）")
        from magpie.engines import Job, gallerydl
        job = Job(url="https://x", site=sites.detect("https://instagram.com/p/x"), workdir=self.home,
                  cfg=config.load(), log=lambda *_: None)
        gallerydl.configure(job)
        self.assertIn({"name": "mtime"}, gconfig.get(("extractor",), "postprocessors"))
        gconfig.clear()

    def test_gallerydl_post_date_from_mtime(self):
        from magpie.engines import gallerydl
        p = self.home / "a.jpg"
        p.write_bytes(b"x")
        os.utime(str(p), (WHEN, WHEN))
        self.assertEqual(gallerydl._post_date(p, time.time()), os.stat(str(p)).st_mtime)
        os.utime(str(p), None)
        self.assertEqual(gallerydl._post_date(p, time.time()), 0)                # 剛下載的時間：不知道


if __name__ == "__main__":
    unittest.main()
