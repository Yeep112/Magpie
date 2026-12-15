"""v0.5.1：直接按捷徑時補下載離線佇列、通知說捷徑本身要不要重新加入。"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import remove_tree
from tests.test_core_cli import FakeEngine, OnPhone
from tests.test_v040 import offline, online, run

from magpie import cli

from magpie import queue, shortcut


def patched_update(updated=False, msg="已經是最新版 v0.5.1", engines_ok=True, latest=None):
    patches = [mock.patch("magpie.updater.update_app", return_value=(updated, msg)),
               mock.patch("magpie.updater.upgrade_engines", return_value=engines_ok),
               mock.patch("magpie.updater.mark_checked")]
    if latest is not None:
        patches.append(mock.patch("magpie.shortcut.latest_version", return_value=latest))
    return patches


class DirectTapTest(OnPhone):
    def grab(self, texts, version=None, is_online=online, engines=None):
        engines = engines or {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}
        with mock.patch("magpie.cli._open_url") as back, mock.patch("magpie.shortcut.time.sleep") as sleep, \
                mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            code, out = run(cli.cmd_grab, texts, shortcut_version=version, is_online=is_online, engines=engines)
        return code, out, back, sleep

    def notice(self):
        return shortcut.notice_file().read_text(encoding="utf-8")

    def tap(self, is_online=online, engines=None, **kw):
        ps = patched_update(**kw)
        for p in ps:
            p.start()
        try:
            return self.grab([""], version=shortcut.CURRENT_VERSION, is_online=is_online, engines=engines)
        finally:
            for p in reversed(ps):
                p.stop()

    def test_tap_retries_offline_queue_after_update(self):
        queue.add("https://youtu.be/offline1")
        queue.add("https://youtu.be/offline2")
        engine = FakeEngine("ytdlp", files=["a.mp4"])
        code, out, back, _ = self.tap(engines={"ytdlp": engine})
        self.assertEqual(code, 0)
        self.assertEqual(queue.due(), [])                       # 補完了，佇列清空
        notice = self.notice()
        self.assertIn("已經是最新版", notice)
        self.assertIn("補下載離線時記下的 2 個連結", notice)
        self.assertIn("存進照片", notice)
        back.assert_called_once_with("shortcuts://")

    def test_tap_without_queue_only_updates(self):
        with mock.patch("magpie.core.grab") as grab:
            code, out, back, _ = self.tap()
        grab.assert_not_called()
        self.assertNotIn("補下載", self.notice())
        self.assertIn("要下載：在 app 裡按「分享」→ Magpie", self.notice())

    def test_tap_offline_tells_how_many_are_waiting(self):
        queue.add("https://youtu.be/offline1")
        with mock.patch("magpie.updater.update_app") as up, mock.patch("magpie.core.grab") as grab:
            code, out, back, _ = self.grab([""], version=shortcut.CURRENT_VERSION, is_online=offline)
        up.assert_not_called()
        grab.assert_not_called()
        self.assertIn("還有 1 個離線時記下的連結", self.notice())
        self.assertEqual(queue.due(), ["https://youtu.be/offline1"])   # 還在，等有網路

    def test_tap_says_shortcut_is_current(self):
        self.tap(latest=shortcut.CURRENT_VERSION)
        self.assertIn(f"捷徑是最新版（第 {shortcut.CURRENT_VERSION} 版）", self.notice())

    def test_tap_says_shortcut_needs_reinstall(self):
        self.tap(latest=shortcut.CURRENT_VERSION + 1)
        notice = self.notice()
        self.assertIn("捷徑有新版", notice)
        self.assertIn(shortcut.UPDATE_PAGE, notice)
        self.assertEqual(notice.count("捷徑有新版"), 1)             # 不會跟一般的提醒重複兩次

    def test_failed_backlog_does_not_count_as_error(self):
        queue.add("https://youtu.be/broken")
        engine = FakeEngine("ytdlp", error="壞掉了")
        code, out, back, _ = self.tap(engines={"ytdlp": engine})
        self.assertEqual(code, 0)
        self.assertIn("補下載離線時記下的 1 個連結", self.notice())


class LatestVersionTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="magpie_test_"))

    def tearDown(self):
        remove_tree(self.dir)

    def test_reads_new_version_from_disk(self):
        f = self.dir / "shortcut.py"
        f.write_text("x = 1\nCURRENT_VERSION = 7      # 註解\n", encoding="utf-8")
        self.assertEqual(shortcut.latest_version(f), 7)

    def test_falls_back_to_memory(self):
        self.assertEqual(shortcut.latest_version(self.dir / "沒有這個檔案.py"), shortcut.required_version())
        f = self.dir / "shortcut.py"
        f.write_text("沒有版本\n", encoding="utf-8")
        self.assertEqual(shortcut.latest_version(f), shortcut.required_version())

    def test_real_file_matches_memory(self):
        self.assertEqual(shortcut.latest_version(), shortcut.required_version())

    def test_status_line(self):
        self.assertIn("不用重新加入", shortcut.shortcut_status_line(2, latest=2))
        self.assertIn("請重新加入", shortcut.shortcut_status_line(2, latest=3))


if __name__ == "__main__":
    unittest.main()
