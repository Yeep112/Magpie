"""下載流程和命令列：用假的引擎，不連網路。"""
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.helpers import TempHome

from magpie import cli, config, core, paths, queue, sites
from magpie.engines import Download, EngineError, NeedLogin, Unsupported


class FakeEngine:
    def __init__(self, name, files=(), error=None, ok=True):
        self.NAME = name
        self.files = files
        self.error = error
        self.ok = ok
        self.calls = 0
        self.seen_cookie = "unset"

    def available(self):
        return (True, "test") if self.ok else (False, "沒有安裝")

    def download(self, job):
        self.calls += 1
        self.seen_cookie = job.cookiefile
        if self.error:
            raise self.error
        out = []
        for name in self.files:
            p = Path(job.workdir) / name
            p.write_bytes(b"data")
            out.append(Download(path=p, title="t"))
        return out


def online():
    return True


def offline():
    return False


class OnPhone(TempHome):
    """這些測試模擬在 iPhone 上（照片 app 的待存區只有手機有）。"""

    def setUp(self):
        super().setUp()
        p = mock.patch("magpie.paths.is_ios", return_value=True)
        p.start()
        self.addCleanup(p.stop)


class CoreTest(OnPhone):
    def grab(self, url, engines, cfg=None, is_online=online):
        return core.grab(url, cfg or config.load(), engines=engines, is_online=is_online, log=lambda *_: None)

    def test_falls_through_unsupported_to_next_engine(self):
        a = FakeEngine("gallerydl", error=Unsupported("no"))
        b = FakeEngine("ytdlp", files=["clip.mp4"])
        res = self.grab("https://www.instagram.com/reel/x/", {"gallerydl": a, "ytdlp": b})
        self.assertEqual(res.status, "ok")
        self.assertEqual(res.engine, "ytdlp")
        self.assertEqual((a.calls, b.calls), (1, 1))
        self.assertEqual(res.to_photos, 1)
        self.assertTrue(Path(res.files[0]).parent == paths.inbox())
        self.assertTrue(Path(res.files[0]).name.startswith("instagram_"))

    def test_unavailable_engine_skipped(self):
        a = FakeEngine("gallerydl", ok=False)
        b = FakeEngine("ytdlp", files=["a.jpg"])
        res = self.grab("https://www.instagram.com/p/x/", {"gallerydl": a, "ytdlp": b})
        self.assertTrue(res.ok)
        self.assertEqual(a.calls, 0)

    def test_non_photo_formats_go_to_files(self):
        e = FakeEngine("ytdlp", files=["song.m4a", "v.webm", "ok.mp4"])
        res = self.grab("https://youtu.be/x", {"ytdlp": e})
        self.assertEqual((res.to_photos, res.to_files), (1, 2))
        self.assertTrue(all(Path(f).exists() for f in res.files))
        self.assertTrue((paths.downloads() / "youtube").is_dir())

    def test_save_to_files_setting(self):
        cfg = config.set_values(config.load(), ["save_to=files"])
        e = FakeEngine("ytdlp", files=["ok.mp4"])
        res = self.grab("https://youtu.be/x", {"ytdlp": e}, cfg=cfg)
        self.assertEqual((res.to_photos, res.to_files), (0, 1))

    def test_need_login_message_mentions_cookies(self):
        engines = {n: FakeEngine(n, error=NeedLogin("login required")) for n in ("ytdlp", "gallerydl", "ogmeta")}
        res = self.grab("https://weverse.io/x/artist/1", engines)
        self.assertEqual(res.status, "need_login")
        self.assertIn("cookies", res.message)

    def test_cookie_file_is_passed(self):
        (paths.cookies_dir() / "instagram.txt").write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")
        e = FakeEngine("gallerydl", files=["a.jpg"])
        self.grab("https://www.instagram.com/p/x/", {"gallerydl": e})
        self.assertEqual(Path(e.seen_cookie).name, "instagram.txt")
        cfg = config.set_values(config.load(), ["use_cookies=false"])
        self.grab("https://www.instagram.com/p/y/", {"gallerydl": e}, cfg=cfg)
        self.assertIsNone(e.seen_cookie)

    def test_offline_queues_without_calling_engines(self):
        e = FakeEngine("ytdlp", files=["a.mp4"])
        res = self.grab("https://youtu.be/x", {"ytdlp": e}, is_online=offline)
        self.assertEqual(res.status, "queued")
        self.assertEqual(e.calls, 0)
        self.assertEqual(queue.due(), ["https://youtu.be/x"])

    def test_network_error_is_queued(self):
        e = FakeEngine("ytdlp", error=EngineError("Connection reset by peer"))
        res = self.grab("https://youtu.be/x", {"ytdlp": e})
        self.assertEqual(res.status, "queued")
        self.assertIn("https://youtu.be/x", queue.due())

    def test_engine_crash_does_not_stop_others(self):
        class Boom(FakeEngine):
            def download(self, job):
                raise ZeroDivisionError("bug")
        res = self.grab("https://www.pinterest.com/pin/1/",
                        {"gallerydl": Boom("gallerydl"), "ytdlp": FakeEngine("ytdlp", files=["a.gif"])})
        self.assertTrue(res.ok)

    def test_plain_failure_not_queued(self):
        e = FakeEngine("ytdlp", error=EngineError("Video unavailable"))
        res = self.grab("https://youtu.be/x", {"ytdlp": e})
        self.assertEqual(res.status, "failed")
        self.assertEqual(queue.due(), [])

    def test_temp_folder_cleaned(self):
        self.grab("https://youtu.be/x", {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])})
        self.assertEqual(list(paths.tmp_dir().iterdir()), [])

    def test_pinterest_app_short_link_is_expanded(self):
        seen = {}

        class Spy(FakeEngine):
            def download(self, job):
                seen["url"] = job.url
                return super().download(job)
        full = "https://www.pinterest.com/pin/858146903966145189/sent/?invite_code=x"
        res = core.grab("https://pin.it/3xYz9Ab", config.load(), engines={"gallerydl": Spy("gallerydl", files=["a.gif"])},
                        is_online=online, log=lambda *_: None, expand=lambda u: full)
        self.assertTrue(res.ok)
        self.assertEqual(seen["url"], full)
        self.assertEqual(res.site, "pinterest")
        self.assertEqual(res.to_photos, 1)              # GIF 直接存進照片

    def test_short_link_expand_failure_keeps_original(self):
        def boom(u):
            raise OSError("offline")
        self.assertEqual(core.expand_short_url("https://pin.it/abc", opener=boom), "https://pin.it/abc")
        self.assertEqual(core.expand_short_url("https://youtu.be/abc", opener=boom), "https://youtu.be/abc")

    def test_desktop_never_uses_inbox(self):
        with mock.patch("magpie.paths.is_ios", return_value=False):
            res = self.grab("https://youtu.be/x", {"ytdlp": FakeEngine("ytdlp", files=["a.mp4", "b.jpg"])})
        self.assertEqual((res.to_photos, res.to_files), (0, 2))
        self.assertEqual(list(paths.inbox().iterdir()), [])
        self.assertIn(str(paths.downloads()), res.message)

    def test_finish_inbox(self):
        (paths.inbox() / "a.jpg").write_bytes(b"x")
        self.assertEqual(core.finish_inbox(), 1)
        self.assertEqual(list(paths.inbox().iterdir()), [])

    def test_keep_copy_puts_a_copy_in_files(self):
        cfg = config.set_values(config.load(), ["keep_copy=true"])
        res = self.grab("https://youtu.be/x", {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}, cfg=cfg)
        self.assertEqual(res.to_photos, 1)
        self.assertEqual(len(list((paths.downloads() / "youtube").iterdir())), 1)
        self.assertEqual(len(list(paths.inbox().iterdir())), 1)


class CliTest(OnPhone):
    def run_cli(self, fn, *a, **kw):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = fn(*a, **kw)
        return code, buf.getvalue()

    def test_offline_then_online_backlog(self):
        engines = {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}
        code, out = self.run_cli(cli.cmd_grab, ["https://youtu.be/one"], is_online=offline, engines=engines)
        self.assertEqual(code, 0)
        self.assertIn("沒有網路", out)
        self.assertEqual(queue.due(), ["https://youtu.be/one"])
        with mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            code, out = self.run_cli(cli.cmd_grab, ["https://youtu.be/two"], is_online=online, engines=engines)
        self.assertEqual(code, 0)
        self.assertIn("補下載", out)
        self.assertEqual(queue.due(), [])
        self.assertEqual(engines["ytdlp"].calls, 2)

    def test_failed_backlog_item_counts_tries(self):
        queue.add("https://youtu.be/bad")
        engines = {"ytdlp": FakeEngine("ytdlp", error=EngineError("Video unavailable"))}
        for _ in range(queue.MAX_TRIES):
            with mock.patch("magpie.updater.maybe_auto_update", return_value=None):
                self.run_cli(cli.cmd_queue, "run", is_online=online, engines=engines)
        self.assertEqual(queue.due(), [])
        self.assertEqual(len(queue.load()), 1)       # 還留著，讓人看得到

    def test_no_url(self):
        code, out = self.run_cli(cli.cmd_grab, ["hello"], is_online=online, engines={})
        self.assertEqual(code, 2)

    def test_failure_exit_code(self):
        engines = {"ytdlp": FakeEngine("ytdlp", error=EngineError("Video unavailable"))}
        with mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            code, out = self.run_cli(cli.cmd_grab, ["https://youtu.be/x"], is_online=online, engines=engines)
        self.assertEqual(code, 1)
        self.assertIn("✗", out)

    def test_shortcut_returns_to_shortcuts_only_when_asked(self):
        engines = {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}
        with mock.patch("magpie.updater.maybe_auto_update", return_value=None), \
                mock.patch("magpie.cli._open_url") as op:
            self.run_cli(cli.cmd_grab, ["https://youtu.be/x"], is_online=online, engines=engines)
            op.assert_not_called()
            self.run_cli(cli.cmd_grab, ["https://youtu.be/y"], shortcut=True, is_online=online, engines=engines)
            op.assert_called_once()
            self.assertEqual(op.call_args[0][0], "shortcuts://")

    def test_last_run_written(self):
        engines = {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}
        with mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            self.run_cli(cli.cmd_grab, ["https://youtu.be/x"], is_online=online, engines=engines)
        import json
        data = json.loads(paths.last_run_file().read_text(encoding="utf-8"))
        self.assertEqual(data["results"][0]["status"], "ok")
        self.assertEqual(data["inbox"], 1)

    def test_main_dispatch(self):
        self.assertEqual(self.run_cli(cli.main, ["version"])[0], 0)
        self.assertEqual(self.run_cli(cli.main, ["help"])[0], 0)
        self.assertEqual(self.run_cli(cli.main, ["config", "save_to=nope"])[0], 2)
        code, out = self.run_cli(cli.main, ["config", "quality=480"])
        self.assertEqual(code, 0)
        self.assertEqual(config.load()["quality"], "480")
        self.assertEqual(self.run_cli(cli.main, ["queue"])[0], 0)
        self.assertEqual(self.run_cli(cli.main, ["queue", "clear"])[0], 0)
        self.assertEqual(self.run_cli(cli.main, ["done"])[0], 0)
        self.assertEqual(self.run_cli(cli.main, ["doctor", "--offline"])[0], 0)

    def test_sites_label_shown(self):
        self.assertEqual(sites.detect("https://weverse.io/a").label, "Weverse")


if __name__ == "__main__":
    unittest.main()
