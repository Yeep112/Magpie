"""Weverse 貼文：借用 yt-dlp 的 Weverse 登入和簽名讀貼文資料，下載照片（不連網的測試）。"""
import unittest
from pathlib import Path

from tests.helpers import TempHome, installed

from magpie import config, sites
from magpie.engines import Job, NeedLogin, Unsupported, load_engines
from magpie.engines import weverse

POST = {
    "postId": "4-244650612",
    "publishedAt": 1733800000000,
    "author": {"profileImageUrl": "https://phinf.wevpstatic.net/avatar.jpg"},
    "attachment": {
        "photo": {
            "p1": {"photoId": "p1", "url": "https://phinf.wevpstatic.net/a.jpg", "width": 1440, "height": 1800},
            "p2": {"photoId": "p2", "url": "https://phinf.wevpstatic.net/b.jpg", "width": 1440, "height": 1800},
        },
        "video": {"v1": {"videoId": "v1"}},
    },
}


class WeverseParseTest(unittest.TestCase):
    def test_post_id(self):
        self.assertEqual(weverse.post_id("https://weverse.io/hearts2hearts/artist/4-244650612?hl=zh-tw"), "4-244650612")
        self.assertEqual(weverse.post_id("https://weverse.io/x/fanpost/1-23"), "1-23")
        self.assertEqual(weverse.post_id("https://weverse.io/x/live/1-23"), "")         # 直播交給 yt-dlp

    def test_find_photos_and_date(self):
        self.assertEqual(weverse.find_photos(POST), ["https://phinf.wevpstatic.net/a.jpg",
                                                     "https://phinf.wevpstatic.net/b.jpg"])
        self.assertEqual(weverse.count_videos(POST), 1)
        self.assertEqual(weverse.post_date(POST), 1733800000.0)

    def test_registered_first(self):
        site = sites.detect("https://weverse.io/hearts2hearts/artist/4-244650612")
        self.assertEqual(site.engines[0], "weverse")
        self.assertIn("weverse", load_engines())


class WeverseDownloadTest(TempHome):
    def job(self, url="https://weverse.io/hearts2hearts/artist/4-244650612?hl=zh-tw"):
        return Job(url=url, site=sites.detect(url), workdir=self.home, cfg=config.load(), log=lambda *_: None)

    def get_file(self, url, stem):
        p = Path(self.home) / (stem + ".jpg")
        p.write_bytes(b"x")
        return p

    def test_download_photos(self):
        calls = []

        def call_api(path, vid):
            calls.append(path)
            return POST
        job = self.job()
        out = weverse.download(job, call_api=call_api, get_file=self.get_file)
        self.assertEqual(calls, ["/post/v1.0/post-4-244650612?fieldSet=postV1"])
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0].date, 1733800000.0)
        self.assertTrue(any("影片" in n for n in job.notes))

    def test_video_only_is_unsupported(self):
        with self.assertRaises(Unsupported):
            weverse.download(self.job(), call_api=lambda p, v: {"attachment": {"video": {"v": {}}}},
                             get_file=self.get_file)

    def test_live_url_left_to_ytdlp(self):
        with self.assertRaises(Unsupported):
            weverse.download(self.job("https://weverse.io/x/live/1-2"), call_api=lambda p, v: POST,
                             get_file=self.get_file)

    @unittest.skipUnless(installed("yt_dlp"), "沒裝 yt-dlp（雲端測試會裝）")
    def test_ytdlp_has_weverse_and_needs_login(self):
        ok, why = weverse.available()
        self.assertTrue(ok, why)
        with self.assertRaises(NeedLogin):                         # 沒有 cookies：不連網就知道要登入
            weverse._call_api_with_ytdlp(self.job(), "/post/v1.0/post-1-2?fieldSet=postV1", "1-2")


if __name__ == "__main__":
    unittest.main()
