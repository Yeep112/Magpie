import json
import unittest

from tests.helpers import TempHome

from magpie import config, media, sites


class SitesTest(unittest.TestCase):
    def test_extract_from_share_text(self):
        text = "Found a gif I want you to see! https://pin.it/3xYz9Ab 很可愛。"
        self.assertEqual(sites.extract_urls(text), ["https://pin.it/3xYz9Ab"])

    def test_extract_strips_punctuation_and_dedupes(self):
        text = "看 (https://www.instagram.com/p/AbC123/), 還有 https://www.instagram.com/p/AbC123/ 和「https://youtu.be/xyz」"
        self.assertEqual(sites.extract_urls(text),
                         ["https://www.instagram.com/p/AbC123/", "https://youtu.be/xyz"])

    def test_extract_bare_short_links(self):
        self.assertEqual(sites.extract_urls("pin.it/abcDEF"), ["https://pin.it/abcDEF"])
        self.assertEqual(sites.extract_urls(""), [])
        self.assertEqual(sites.extract_urls(None), [])

    def test_detect_each_site(self):
        cases = {
            "https://www.youtube.com/watch?v=abc": "youtube",
            "https://m.youtube.com/shorts/abc": "youtube",
            "https://youtu.be/abc": "youtube",
            "https://www.instagram.com/reel/abc/": "instagram",
            "https://www.facebook.com/watch?v=1": "facebook",
            "https://fb.watch/abc/": "facebook",
            "https://m.facebook.com/story.php?id=1": "facebook",
            "https://www.threads.net/@user/post/abc": "threads",
            "https://www.threads.com/@user/post/abc": "threads",
            "https://weverse.io/bts/artist/1-123": "weverse",
            "https://www.pinterest.com/pin/123/": "pinterest",
            "https://jp.pinterest.com/pin/123/": "pinterest",
            "https://www.pinterest.co.uk/pin/123/": "pinterest",
            "https://pin.it/abc": "pinterest",
            "https://x.com/user/status/1": "x",
            "https://twitter.com/user/status/1": "x",
            "https://www.tiktok.com/@u/video/1": "tiktok",
            "https://example.com/video": "other",
            "not a url": "other",
        }
        for url, key in cases.items():
            self.assertEqual(sites.detect(url).key, key, url)

    def test_lookalike_domains_are_not_matched(self):
        self.assertEqual(sites.detect("https://notinstagram.com/p/1").key, "other")
        self.assertEqual(sites.detect("https://youtube.com.evil.example/x").key, "other")

    def test_every_site_has_engines(self):
        for s in sites.SITES + (sites.OTHER,):
            self.assertTrue(s.engines, s.key)
            for e in s.engines:
                self.assertIn(e, ("ytdlp", "gallerydl", "threads", "weverse", "ogmeta"))


class MediaTest(TempHome):
    def test_clean_name_keeps_cjk_and_removes_bad_chars(self):
        self.assertEqual(media.clean_name('뷔 V: "Love"/Me?'), "뷔 V Love Me")
        self.assertEqual(media.clean_name("   "), "magpie")
        self.assertEqual(len(media.clean_name("가" * 200, 60)), 60)

    def test_unique_path(self):
        (self.home / "a.jpg").write_bytes(b"x")
        self.assertEqual(media.unique_path(self.home, "a.jpg").name, "a (2).jpg")
        self.assertEqual(media.unique_path(self.home, "b.jpg").name, "b.jpg")

    def test_is_media_skips_partial_files(self):
        self.assertTrue(media.is_media("x.mp4"))
        self.assertTrue(media.is_media("x.GIF"))
        for junk in ("x.mp4.part", "x.f137.mp4.part", "x.info.json", "x.ytdl", ".hidden.jpg", "x.txt"):
            self.assertFalse(media.is_media(junk), junk)

    def test_photo_ok(self):
        self.assertTrue(media.photo_ok("a.mp4"))
        self.assertTrue(media.photo_ok("a.gif"))
        self.assertFalse(media.photo_ok("a.webm"))
        self.assertFalse(media.photo_ok("a.m4a"))


class ConfigTest(TempHome):
    def test_defaults_when_missing(self):
        self.assertEqual(config.load(), config.DEFAULTS)

    def test_set_and_save(self):
        cfg = config.set_values(config.load(), ["save_to=files", "quality=720", "keep_copy=是"])
        config.save(cfg)
        again = config.load()
        self.assertEqual(again["save_to"], "files")
        self.assertEqual(again["quality"], "720")
        self.assertIs(again["keep_copy"], True)

    def test_invalid_values_rejected_and_nothing_changed(self):
        cfg = config.load()
        for bad in (["save_to=icloud"], ["nope=1"], ["quality"], ["max_title_length=-3"], ["audio_only=maybe"]):
            with self.assertRaises(ValueError):
                config.set_values(cfg, bad)
        self.assertEqual(config.load(), config.DEFAULTS)

    def test_broken_file_falls_back_to_defaults(self):
        (self.home / "config.json").write_text("{ not json", encoding="utf-8")
        self.assertEqual(config.load(), config.DEFAULTS)
        self.assertTrue((self.home / "config.json.broken").exists())

    def test_bad_value_in_file_uses_default_and_unknown_keys_kept(self):
        (self.home / "config.json").write_text(json.dumps({"save_to": "cloud", "future": 1}), encoding="utf-8")
        cfg = config.load()
        self.assertEqual(cfg["save_to"], "photos")
        self.assertEqual(cfg["future"], 1)

    def test_describe_lists_every_setting(self):
        text = config.describe(config.load())
        for key in config.SETTINGS:
            self.assertIn(key, text)


if __name__ == "__main__":
    unittest.main()
