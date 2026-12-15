"""v0.6.1：存進照片的檔案日期用「現在」（影片上傳／貼文的舊日期會讓照片 app 排到很前面，看起來像沒存到）。"""
import io
import os
import time
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.helpers import TempHome
from tests.test_core_cli import OnPhone
from tests.test_v050 import JPEG, online

from magpie import cli, config, paths, postdate
from magpie.engines import Download
from magpie.engines.ytdlp import build_options

OLD = time.mktime((2021, 5, 6, 12, 0, 0, 0, 0, -1))


class FakeRun:
    """假的 ffmpeg：照參數寫出輸出檔，記下 creation_time。"""

    def __init__(self, code=0):
        self.code = code
        self.calls = []

    def __call__(self, args, stdout_path=None):
        self.calls.append(args)
        if self.code == 0:
            Path(args[-1]).write_bytes(Path(args[args.index("-i") + 1]).read_bytes())
        return self.code


class OldFileEngine:
    """像 yt-dlp／gallery-dl：檔案時間是很久以前的上傳時間。"""
    name = "ytdlp"

    def __init__(self, ext=".mp4"):
        self.ext = ext

    def available(self):
        return True, "test"

    def download(self, job):
        p = Path(job.workdir) / f"short{self.ext}"
        p.write_bytes(JPEG if self.ext == ".jpg" else b"video")
        os.utime(str(p), (OLD, OLD))
        return [Download(path=p, date=OLD)]


class MakeFreshTest(TempHome):
    def setUp(self):
        super().setUp()
        self.dir = paths.downloads()

    def test_video_gets_now(self):
        f = self.dir / "a.mp4"
        f.write_bytes(b"video")
        os.utime(str(f), (OLD, OLD))
        run = FakeRun()
        self.assertTrue(postdate.make_fresh(f, run=run))
        self.assertIn(f"creation_time={time.strftime('%Y', time.gmtime())}", " ".join(run.calls[0]))
        self.assertAlmostEqual(f.stat().st_mtime, time.time(), delta=5)
        self.assertEqual([p.name for p in self.dir.iterdir()], ["a.mp4"])       # 沒留下暫存檔

    def test_image_only_touches_time(self):
        f = self.dir / "a.jpg"
        f.write_bytes(JPEG)
        os.utime(str(f), (OLD, OLD))
        self.assertFalse(postdate.make_fresh(f, run=FakeRun()))
        self.assertEqual(f.read_bytes(), JPEG)
        self.assertAlmostEqual(f.stat().st_mtime, time.time(), delta=5)

    def test_ffmpeg_failure_keeps_file(self):
        f = self.dir / "a.mp4"
        f.write_bytes(b"video")
        self.assertFalse(postdate.make_fresh(f, run=FakeRun(code=1)))
        self.assertEqual(f.read_bytes(), b"video")
        self.assertEqual([p.name for p in self.dir.iterdir()], ["a.mp4"])

    def test_missing_file_does_not_raise(self):
        self.assertFalse(postdate.make_fresh(self.dir / "沒有.mp4", run=FakeRun(code=1)))


class GrabFreshDateTest(OnPhone):
    def grab(self, engine):
        with mock.patch("magpie.cli._open_url"), mock.patch("magpie.updater.maybe_auto_update", return_value=None), \
                mock.patch("magpie.engines.Job.run", side_effect=lambda args, stdout_path=None: FakeRun()(args)):
            with redirect_stdout(io.StringIO()):
                cli.cmd_grab(["https://youtube.com/shorts/abc"], shortcut_version=2, is_online=online,
                             engines={"ytdlp": engine})
        return next(paths.inbox().iterdir())

    def test_saved_video_is_dated_now(self):
        f = self.grab(OldFileEngine(".mp4"))
        self.assertAlmostEqual(f.stat().st_mtime, time.time(), delta=5)

    def test_saved_image_is_dated_now(self):
        f = self.grab(OldFileEngine(".jpg"))
        self.assertAlmostEqual(f.stat().st_mtime, time.time(), delta=5)

    def test_post_date_on_keeps_old_date(self):
        config.save(config.set_values(config.load(), ["post_date=true"]))
        f = self.grab(OldFileEngine(".jpg"))
        self.assertAlmostEqual(f.stat().st_mtime, OLD, delta=2)


class YtdlpOptionTest(TempHome):
    def test_ytdlp_does_not_set_upload_time(self):
        job = mock.Mock(cfg={}, workdir=str(paths.downloads()), cookiefile=None, log=lambda *_: None)
        job.site.key = "youtube"
        self.assertFalse(build_options(job)["updatetime"])
