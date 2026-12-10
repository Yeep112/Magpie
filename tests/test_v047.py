"""v0.4.7：Threads 自己讀貼文資料（gallery-dl、yt-dlp 都不支援 Threads）。"""
import json
import unittest
from pathlib import Path

from tests.helpers import TempHome

from magpie import config, sites
from magpie.engines import Job, Unsupported, load_engines
from magpie.engines import threads


def page_with(*blobs):
    scripts = "".join(f'<script type="application/json" data-sjs>{json.dumps(b)}</script>' for b in blobs)
    return f"<html><head></head><body>{scripts}</body></html>"


POST = {
    "require": [["ScheduledServerJS", {"__bbox": {"result": {"data": {"data": {"edges": [{"node": {"thread_items": [
        {"post": {"code": "DguKzJok0eg", "carousel_media": [
            {"image_versions2": {"candidates": [
                {"url": "https://cdn.example/small1.jpg", "width": 320, "height": 400},
                {"url": "https://cdn.example/big1.jpg", "width": 1440, "height": 1800}]}},
            {"video_versions": [{"type": 101, "url": "https://cdn.example/clip2.mp4"}],
             "image_versions2": {"candidates": [{"url": "https://cdn.example/cover2.jpg", "width": 1080, "height": 1920}]}},
        ]}},
        {"post": {"code": "REPLY123", "image_versions2": {"candidates": [
            {"url": "https://cdn.example/reply.jpg", "width": 1080, "height": 1080}]}}},
    ]}}]}}}}}]],
}


class ThreadsParseTest(unittest.TestCase):
    def test_post_code(self):
        self.assertEqual(threads.post_code(
            "https://www.threads.com/@kam041211/post/DguKzJok0eg?xmt=AQG0&slof=1"), "DguKzJok0eg")
        self.assertEqual(threads.post_code("https://www.threads.net/t/CvBIUAdrTOz"), "CvBIUAdrTOz")
        self.assertEqual(threads.post_code("https://www.threads.com/@someone"), "")

    def test_carousel_best_image_and_video(self):
        got = threads.find_media(page_with({"other": 1}, POST), "DguKzJok0eg")
        self.assertEqual(got, [("https://cdn.example/big1.jpg", "image"), ("https://cdn.example/clip2.mp4", "video")])

    def test_only_this_post_not_replies(self):
        got = threads.find_media(page_with(POST), "REPLY123")
        self.assertEqual(got, [("https://cdn.example/reply.jpg", "image")])
        self.assertEqual(threads.find_media(page_with(POST), "NOTHERE"), [])

    def test_post_inside_json_string(self):
        """Threads 把 JSON 包成字串放在另一段 JSON 裡（使用者手機上 image_versions2 有 9 次但找不到）。"""
        inner = json.dumps({"data": {"post": {"code": "DguKzJok0eg", "image_versions2": {"candidates": [
            {"url": "https://cdn.example/n.jpg", "width": 1080, "height": 1350}]}}}})
        page = page_with({"require": [["X", {"payload": inner}]]})
        self.assertEqual(threads.find_media(page, "DguKzJok0eg"), [("https://cdn.example/n.jpg", "image")])

    def test_media_found_by_post_id(self):
        page = page_with({"a": {"code": "DguKzJok0eg", "pk": "999"}},
                         {"b": {"media": {"pk": "999", "DguKzJok0eg": 1, "carousel_media": [
                             {"image_versions2": {"candidates": [{"url": "https://cdn.example/p1.jpg", "width": 1}]}},
                             {"video_versions": [{"url": "https://cdn.example/p2.mp4"}]}]}}})
        self.assertEqual(threads.find_media(page, "DguKzJok0eg"),
                         [("https://cdn.example/p1.jpg", "image"), ("https://cdn.example/p2.mp4", "video")])

    def test_broken_json_ignored(self):
        bad = '<script type="application/json">{"code":"DguKzJok0eg", broken</script>'
        self.assertEqual(threads.find_media(bad + page_with(POST), "DguKzJok0eg")[0][1], "image")

    def test_registered_first_for_threads(self):
        site = sites.detect("https://www.threads.com/@a/post/DguKzJok0eg")
        self.assertEqual(site.key, "threads")
        self.assertEqual(site.engines[0], "threads")
        self.assertIn("threads", load_engines())
        self.assertNotIn("Claude", site.login_hint)               # 給其他使用者看的訊息


class ThreadsDownloadTest(TempHome):
    def job(self, url):
        return Job(url=url, site=sites.detect(url), workdir=self.home, cfg=config.load(), log=lambda *_: None)

    def test_download_with_fake_network(self):
        fetched = []

        def get_file(url, stem):
            fetched.append(url)
            p = Path(self.home) / (stem + (".mp4" if url.endswith(".mp4") else ".jpg"))
            p.write_bytes(b"data")
            return p

        out = threads.download(self.job("https://www.threads.com/@a/post/DguKzJok0eg?x=1"),
                               fetch=lambda u: page_with(POST), get_file=get_file)
        self.assertEqual(len(out), 2)
        self.assertEqual(fetched, ["https://cdn.example/big1.jpg", "https://cdn.example/clip2.mp4"])

    def test_not_found_is_unsupported(self):
        with self.assertRaises(Unsupported):
            threads.download(self.job("https://www.threads.com/@a/post/NOTHERE"),
                             fetch=lambda u: page_with(POST), get_file=lambda u, s: None)
        with self.assertRaises(Unsupported):
            threads.download(self.job("https://www.threads.com/@a"), fetch=lambda u: "", get_file=lambda u, s: None)


EMBED = (
    '<div><img class="HeaderProfile" src="https://scontent.cdninstagram.com/v/t51.2885-19/pic_s150x150.jpg?x=1">'
    '<img src="https://scontent-tpe1-1.cdninstagram.com/v/t51.29350-15/a_640.jpg?a=1&amp;b=2" '
    'srcset="https://scontent-tpe1-1.cdninstagram.com/v/t51.29350-15/a_640.jpg?a=1&amp;b=2 640w, '
    'https://scontent-tpe1-1.cdninstagram.com/v/t51.29350-15/a_1440.jpg?a=1&amp;b=2 1440w">'
    '<img src="https://scontent-tpe1-1.cdninstagram.com/v/t51.29350-15/b.jpg">'
    '<video poster="https://x.cdninstagram.com/p.jpg"><source src="https://scontent.cdninstagram.com/o1/v/c.mp4?e=1" type="video/mp4"></video>'
    '<img src="https://static.cdninstagram.com/rsrc.php/logo.png" class="x">'
    '<img src="https://example.com/notcdn.jpg"></div>')

COOKIES = ("# Netscape HTTP Cookie File\n"
           "#HttpOnly_.instagram.com\tTRUE\t/\tTRUE\t2000000000\tsessionid\tSECRET\n"
           ".instagram.com\tTRUE\t/\tTRUE\t2000000000\tcsrftoken\tTOKEN\n")


class ThreadsCookieAndInspectTest(TempHome):
    def test_instagram_cookies_rewritten_for_threads(self):
        from magpie import paths
        f = paths.cookies_dir() / "www.instagram.com_cookies.txt"
        f.write_text(COOKIES, encoding="utf-8")
        self.assertEqual(threads.instagram_cookie_file(), f)
        jar = threads.load_jar(f, as_threads=True)
        doms = sorted({c.domain for c in jar})
        self.assertEqual(doms, [".threads.com", ".threads.net"])
        self.assertIn("sessionid", {c.name for c in jar})
        self.assertIsNone(threads.load_jar(paths.cookies_dir() / "missing.txt"))
        plain = threads.load_jar(f)                      # #HttpOnly_ 開頭的行也要讀到（Python 3.9 內建的會漏掉）
        self.assertEqual({c.name for c in plain}, {"sessionid", "csrftoken"})

    def test_download_borrows_instagram_cookies(self):
        from unittest import mock
        from magpie import paths
        (paths.cookies_dir() / "instagram.txt").write_text(COOKIES, encoding="utf-8")
        seen = {}

        def fake_fetch_page(url, cookiefile=None, opener=None, borrowed=False, with_url=False):
            seen.update(cookie=cookiefile, borrowed=borrowed)
            return page_with(POST)
        url = "https://www.threads.com/@a/post/DguKzJok0eg"
        job = Job(url=url, site=sites.detect(url), workdir=self.home, cfg=config.load(), log=lambda *_: None)

        def get_file(u, stem):
            p = Path(self.home) / (stem + ".jpg")
            p.write_bytes(b"x")
            return p
        with mock.patch.object(threads, "fetch_page", fake_fetch_page):
            threads.download(job, get_file=get_file)
        self.assertTrue(seen["borrowed"])
        self.assertEqual(seen["cookie"].name, "instagram.txt")

    def test_inspect_prints_summary_only(self):
        import io
        from contextlib import redirect_stdout
        from unittest import mock
        from magpie import cli, paths
        (paths.cookies_dir() / "instagram.txt").write_text(COOKIES, encoding="utf-8")
        page = "<title>Threads</title>" + page_with(POST)
        def fake(*a, **k):
            return (page, "https://www.threads.com/@a/post/DguKzJok0eg") if k.get("with_url") else EMBED
        with mock.patch.object(threads, "fetch_page", fake):
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cli.main(["inspect", "https://www.threads.com/@a/post/DguKzJok0eg?xmt=1"])
        out = buf.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("找到的檔案：2 個", out)
        self.assertIn("Instagram 的 cookies（借用）", out)
        self.assertIn("不帶 cookies", out)
        self.assertNotIn("SECRET", out)
        self.assertTrue((paths.logs_dir() / "page.html").exists())
        self.assertIn("嵌入版", out)
        self.assertIn("找到的檔案：3 個（影片 1 個）", out)


class ThreadsEmbedTest(TempHome):
    def test_embed_url(self):
        self.assertEqual(threads.embed_url("https://www.threads.com/@a/post/DgwK7wXjzty?xmt=1&slof=1"),
                         "https://www.threads.com/@a/post/DgwK7wXjzty/embed")

    def test_find_embed_media(self):
        got = threads.find_embed_media(EMBED)
        urls = [u for u, _ in got]
        self.assertIn("https://scontent-tpe1-1.cdninstagram.com/v/t51.29350-15/a_1440.jpg?a=1&b=2", urls)   # srcset 最大、&amp; 還原
        self.assertNotIn("https://scontent-tpe1-1.cdninstagram.com/v/t51.29350-15/a_640.jpg?a=1&b=2", urls)
        self.assertFalse(any("s150x150" in u for u in urls))                                         # 不要大頭貼
        self.assertFalse(any("example.com" in u for u in urls))
        self.assertIn(("https://scontent.cdninstagram.com/o1/v/c.mp4?e=1", "video"), got)

    def test_download_falls_back_to_embed(self):
        no_media = "<html>" + '<script type="application/json">{"code":"DgwK7wXjzty"}</script></html>'

        def fetch(u):
            return EMBED if u.endswith("/embed") else no_media

        def get_file(u, stem):
            p = Path(self.home) / (stem + (".mp4" if ".mp4" in u else ".jpg"))
            p.write_bytes(b"x")
            return p
        url = "https://www.threads.com/@a/post/DgwK7wXjzty?xmt=1"
        job = Job(url=url, site=sites.detect(url), workdir=self.home, cfg=config.load(), log=lambda *_: None)
        out = threads.download(job, fetch=fetch, get_file=get_file)
        self.assertEqual(len(out), 3)


class ThreadsBorrowFallbackTest(TempHome):
    def test_borrowed_cookie_error_retries_without(self):
        import urllib.error
        from unittest import mock
        from magpie import paths
        (paths.cookies_dir() / "instagram.txt").write_text(COOKIES, encoding="utf-8")
        calls = []

        def fake_fetch_page(url, cookiefile=None, opener=None, borrowed=False, with_url=False):
            calls.append(bool(cookiefile))
            if cookiefile:
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            return page_with(POST)
        url = "https://www.threads.com/@a/post/DguKzJok0eg"
        job = Job(url=url, site=sites.detect(url), workdir=self.home, cfg=config.load(), log=lambda *_: None)

        def get_file(u, stem):
            p = Path(self.home) / (stem + ".jpg")
            p.write_bytes(b"x")
            return p
        with mock.patch.object(threads, "fetch_page", fake_fetch_page):
            out = threads.download(job, get_file=get_file)
        self.assertEqual(calls, [True, False])
        self.assertEqual(len(out), 2)


if __name__ == "__main__":
    unittest.main()
