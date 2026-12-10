"""v0.4.3：cookies 檔名不用改、doctor 列出 cookies 檔、只抓到預覽圖時明說、gallery-dl 不印長路徑。"""
import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from tests.helpers import TempHome
from tests.test_core_cli import FakeEngine, OnPhone

from magpie import cli, config, core, paths, shortcut, sites
from magpie.engines import EngineError, NeedLogin, cookie_file_for, cookie_site_key


def online():
    return True


class CookieNameTest(TempHome):
    def test_exported_names_are_recognized(self):
        cases = {
            "www.instagram.com_cookies.txt": "instagram", "instagram.txt.txt": "instagram",
            "weverse.io_cookies.txt": "weverse", "x.com_cookies.txt": "x", "twitter.com_cookies.txt": "x",
            "www.facebook.com_cookies.txt": "facebook", "tiktok.com_cookies.txt": "tiktok",
            "random.txt": None, "notes.md": None, "instagram.json": None,
        }
        for name, key in cases.items():
            self.assertEqual(cookie_site_key(name), key, name)

    def test_cookie_file_for_finds_exported_file(self):
        f = paths.cookies_dir() / "www.instagram.com_cookies.txt"
        f.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")
        ig = sites.detect("https://www.instagram.com/p/x/")
        yt = sites.detect("https://youtu.be/x")
        self.assertEqual(cookie_file_for(ig, config.load()), f)
        self.assertIsNone(cookie_file_for(yt, config.load()))          # 別的網站不會拿到 Instagram 的
        exact = paths.cookies_dir() / "instagram.txt"
        exact.write_text("# x\n", encoding="utf-8")
        self.assertEqual(cookie_file_for(ig, config.load()), exact)    # 標準檔名優先

    def test_empty_file_ignored(self):
        (paths.cookies_dir() / "www.instagram.com_cookies.txt").write_text("", encoding="utf-8")
        self.assertIsNone(cookie_file_for(sites.detect("https://instagram.com/p/x"), config.load()))

    def test_doctor_lists_cookie_files(self):
        import time
        line = f".instagram.com\tTRUE\t/\tTRUE\t{int(time.time()) + 90 * 86400}\tsessionid\tSECRETVALUE\n"
        (paths.cookies_dir() / "www.instagram.com_cookies.txt").write_text("# x\n" + line, encoding="utf-8")
        (paths.cookies_dir() / "mystery.txt").write_text("# x\n", encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            cli.cmd_doctor(check_network=False)
        out = buf.getvalue()
        self.assertIn("登入 cookies：Instagram", out)
        self.assertIn("✓ www.instagram.com_cookies.txt → Instagram", out)
        self.assertIn("✗ mystery.txt", out)
        self.assertIn("登入有效到", out)
        self.assertNotIn("SECRETVALUE", out)                            # 不印 cookies 內容


class PreviewWarningTest(OnPhone):
    def grab(self, engines, version=2):
        with mock.patch("magpie.cli._open_url"), mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cli.cmd_grab(["https://www.instagram.com/p/abc/"], shortcut_version=version,
                                    is_online=online, engines=engines)
        return code, buf.getvalue()

    def test_preview_only_is_flagged_with_reason(self):
        engines = {"gallerydl": FakeEngine("gallerydl", error=NeedLogin("login required")),
                   "ytdlp": FakeEngine("ytdlp", error=EngineError("no video")),
                   "ogmeta": FakeEngine("ogmeta", files=["p.jpg"])}
        code, out = self.grab(engines)
        notice = shortcut.notice_file().read_text(encoding="utf-8")
        self.assertIn("只抓到網頁預覽圖", notice)
        self.assertIn("cookies", notice)                                 # 告訴使用者怎麼辦
        self.assertIn("✗ gallerydl：需要登入", out)                       # 畫面上看得到失敗原因

    def test_real_download_not_flagged(self):
        engines = {"gallerydl": FakeEngine("gallerydl", files=["1.jpg", "2.jpg"])}
        self.grab(engines)
        notice = shortcut.notice_file().read_text(encoding="utf-8")
        self.assertIn("存進照片：2 個檔案", notice)
        self.assertNotIn("預覽圖", notice)

    def test_core_marks_preview(self):
        res = core.grab("https://www.instagram.com/p/abc/", config.load(),
                        engines={"ogmeta": FakeEngine("ogmeta", files=["p.jpg"])},
                        is_online=online, log=lambda *_: None)
        self.assertTrue(res.preview)


class GalleryDlQuietTest(TempHome):
    def test_output_mode_null(self):
        try:
            from gallery_dl import config as gconfig
        except ImportError:
            self.skipTest("沒裝 gallery-dl（雲端測試會裝）")
        from magpie.engines import Job, gallerydl
        job = Job(url="https://x", site=sites.detect("https://instagram.com/p/x"), workdir=self.home,
                  cfg=config.load(), cookiefile=None, log=lambda *_: None)
        gallerydl.configure(job)
        self.assertEqual(gconfig.get(("output",), "mode"), "null")
        gconfig.clear()


if __name__ == "__main__":
    unittest.main()
