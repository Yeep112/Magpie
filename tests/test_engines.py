"""引擎：格式字串、合成、網頁預覽解析；有裝 yt-dlp / gallery-dl 時（雲端測試會裝）檢查我們的用法真的被接受。"""
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import TempHome, installed

from magpie import config, sites
from magpie.engines import EngineError, Job, NeedLogin, Unsupported, cookie_file_for, gallerydl, ogmeta, ytdlp


def make_job(home, url="https://youtu.be/x", runner=None, cfg=None):
    work = Path(home) / "work"
    work.mkdir(exist_ok=True)
    return Job(url=url, site=sites.detect(url), workdir=work, cfg=cfg or config.load(),
               log=lambda *_: None, run_command=runner)


class YtdlpTest(TempHome):
    def test_format_strings(self):
        self.assertEqual(ytdlp.format_for(audio_only=True), "bestaudio[ext=m4a]/bestaudio/best")
        f = ytdlp.format_for("720", separate=True)
        self.assertIn("[height<=720]", f)
        self.assertTrue(f.startswith("bestvideo[ext=mp4][vcodec^=avc1]"))
        self.assertNotIn("+", ytdlp.format_for("best", separate=False))

    def test_merge_parts_success(self):
        job = make_job(self.home)
        v = job.workdir / "clip [id].f137.mp4"
        a = job.workdir / "clip [id].f140.m4a"
        v.write_bytes(b"v")
        a.write_bytes(b"a")
        calls = []

        def runner(args):
            calls.append(args)
            Path(args[-1]).write_bytes(b"merged")
            return 0
        job.run_command = runner
        out, failed = ytdlp.merge_parts([v, a], {"137": "video", "140": "audio"}, job)
        self.assertFalse(failed)
        self.assertEqual([p.name for p in out], ["clip [id].mp4"])
        self.assertFalse(v.exists() or a.exists())
        self.assertEqual(calls[0][0], "ffmpeg")
        self.assertIn("copy", calls[0])

    def test_merge_parts_failure_keeps_nothing_merged(self):
        job = make_job(self.home, runner=lambda args: 1)
        v = job.workdir / "c.f1.mp4"
        a = job.workdir / "c.f2.m4a"
        v.write_bytes(b"v")
        a.write_bytes(b"a")
        out, failed = ytdlp.merge_parts([v, a], {"1": "video", "2": "audio"}, job)
        self.assertTrue(failed)
        self.assertFalse((job.workdir / "c.mp4").exists())

    def test_merge_parts_leaves_normal_files(self):
        job = make_job(self.home)
        f = job.workdir / "plain.mp4"
        f.write_bytes(b"x")
        out, failed = ytdlp.merge_parts([f], {}, job)
        self.assertEqual(out, [f])
        self.assertFalse(failed)

    def test_format_kinds(self):
        info = {"requested_formats": [{"format_id": "137", "vcodec": "avc1", "acodec": "none"},
                                      {"format_id": "140", "vcodec": "none", "acodec": "mp4a"}]}
        self.assertEqual(ytdlp._format_kinds(info), {"137": "video", "140": "audio"})
        pl = {"_type": "playlist", "entries": [info, None]}
        self.assertEqual(ytdlp._format_kinds(pl), {"137": "video", "140": "audio"})

    def test_classify_errors(self):
        self.assertIsInstance(ytdlp._classify("ERROR: Unsupported URL: https://x"), Unsupported)
        self.assertIsInstance(ytdlp._classify("ERROR: This content requires login. Use --cookies"), NeedLogin)
        self.assertIsInstance(ytdlp._classify("ERROR: Video unavailable"), EngineError)

    def test_options(self):
        job = make_job(self.home)
        opts = ytdlp.build_options(job)
        self.assertTrue(opts["noplaylist"])
        self.assertNotIn("cookiefile", opts)
        job2 = make_job(self.home, url="https://www.instagram.com/p/x/")
        job2.cookiefile = self.home / "c.txt"
        opts2 = ytdlp.build_options(job2)
        self.assertFalse(opts2["noplaylist"])
        self.assertEqual(opts2["cookiefile"], str(self.home / "c.txt"))

    @unittest.skipUnless(installed("yt_dlp"), "沒裝 yt-dlp（雲端測試會裝）")
    def test_yt_dlp_accepts_our_options_and_formats(self):
        import yt_dlp
        job = make_job(self.home)
        for sep in (True, False):
            with yt_dlp.YoutubeDL(ytdlp.build_options(job, separate=sep)) as ydl:
                ydl.build_format_selector(ydl.params["format"])
        with yt_dlp.YoutubeDL(ytdlp.build_options(job)) as ydl:
            for q in ("best", "1080", "720", "480"):
                ydl.build_format_selector(ytdlp.format_for(q))
            ydl.build_format_selector(ytdlp.format_for(audio_only=True))

    @unittest.skipUnless(installed("yt_dlp"), "沒裝 yt-dlp（雲端測試會裝）")
    def test_yt_dlp_has_extractors_for_our_video_sites(self):
        from yt_dlp.extractor import gen_extractor_classes
        urls = {
            "youtube": "https://www.youtube.com/watch?v=BaW_jenozKc",
            "facebook": "https://www.facebook.com/watch/?v=10153231379946729",
            "instagram": "https://www.instagram.com/reel/Cxyz123abcd/",
            "tiktok": "https://www.tiktok.com/@user/video/6748451240264420610",
        }
        classes = [c for c in gen_extractor_classes() if c.ie_key() != "Generic"]
        for key, url in urls.items():
            self.assertTrue(any(c.suitable(url) for c in classes), key)


class GallerydlTest(TempHome):
    @unittest.skipUnless(installed("gallery_dl"), "沒裝 gallery-dl（雲端測試會裝）")
    def test_configure_and_extractors(self):
        from gallery_dl import config as gconfig
        from gallery_dl import extractor
        job = make_job(self.home, url="https://www.instagram.com/p/x/")
        job.cookiefile = self.home / "c.txt"
        gallerydl.configure(job)
        self.assertEqual(gconfig.get(("extractor",), "base-directory"), str(job.workdir))
        self.assertEqual(gconfig.get(("extractor",), "cookies"), str(job.cookiefile))
        for url in ("https://www.instagram.com/p/CfL2b3aJ5aE/",
                    "https://www.pinterest.com/pin/858146903966145189/",
                    "https://www.pinterest.com/pin/858146903966145189/sent/?invite_code=abc",
                    "https://pin.it/3xYz9Ab",                     # Pinterest app 分享的短網址（展開失敗時的備案）
                    "https://x.com/user/status/1234567890123456789"):
            self.assertIsNotNone(extractor.find(url), url)

    @unittest.skipUnless(installed("gallery_dl"), "沒裝 gallery-dl（雲端測試會裝）")
    def test_unsupported_url_raises_unsupported(self):
        job = make_job(self.home, url="https://example.invalid/page")
        with self.assertRaises(Unsupported):
            gallerydl.download(job)

    def test_not_installed_message(self):
        with mock.patch.object(gallerydl, "available", return_value=(False, "沒有安裝 gallery-dl")):
            with self.assertRaises(EngineError):
                gallerydl.download(make_job(self.home))


class OgmetaTest(TempHome):
    PAGE = """<html><head>
      <meta property="og:image" content="https://cdn.example/a.jpg">
      <meta property="og:image" content="/b.jpg">
      <meta property="og:video" content="https://cdn.example/v.mp4">
      <meta name="twitter:image" content="https://cdn.example/a.jpg">
    </head></html>"""

    def test_parse_order_dedupe_relative(self):
        urls = ogmeta.parse_media_urls(self.PAGE, "https://site.example/post/1")
        self.assertEqual(urls, ["https://cdn.example/v.mp4", "https://cdn.example/a.jpg",
                                "https://site.example/b.jpg"])

    def test_download_with_fake_network(self):
        job = make_job(self.home, url="https://www.threads.net/@u/post/1")

        def fake_file(url, agent, folder, stem):
            p = Path(folder) / (stem + Path(url).suffix)
            p.write_bytes(b"x")
            return p
        with mock.patch.object(ogmeta, "fetch_text", return_value=(self.PAGE, job.url)), \
                mock.patch.object(ogmeta, "fetch_file", side_effect=fake_file):
            out = ogmeta.download(job)
        self.assertEqual(len(out), 3)
        self.assertTrue(job.notes)

    def test_page_without_media_is_unsupported(self):
        job = make_job(self.home)
        with mock.patch.object(ogmeta, "fetch_text", return_value=("<html></html>", job.url)):
            with self.assertRaises(Unsupported):
                ogmeta.download(job)

    def test_unreachable_page(self):
        job = make_job(self.home)
        with mock.patch.object(ogmeta, "fetch_text", side_effect=OSError("timed out")):
            with self.assertRaises(EngineError):
                ogmeta.download(job)


class CookieTest(TempHome):
    def test_cookie_lookup(self):
        site = sites.by_key("weverse")
        cfg = config.load()
        self.assertIsNone(cookie_file_for(site, cfg))
        folder = self.home / "cookies"
        folder.mkdir(exist_ok=True)
        (folder / "weverse.txt").write_text("", encoding="utf-8")
        self.assertIsNone(cookie_file_for(site, cfg))          # 空檔不算
        (folder / "weverse.txt").write_text("# cookies\n", encoding="utf-8")
        self.assertEqual(cookie_file_for(site, cfg).name, "weverse.txt")


if __name__ == "__main__":
    unittest.main()
