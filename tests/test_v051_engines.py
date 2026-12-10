"""v0.5.1：下載引擎（pip）一週才更新一次；下載失敗時馬上更新引擎再試（一天最多一次）。"""
import sys
import types
import unittest
from unittest import mock

from tests.helpers import TempHome
from tests.test_core_cli import FakeEngine, OnPhone
from tests.test_v040 import online, run

from magpie import cli, shortcut, updater

DAY = 86400


class EngineScheduleTest(TempHome):
    def test_never_upgraded_is_due(self):
        self.assertTrue(updater.engines_due())
        self.assertIsNone(updater.engine_age())

    def test_weekly(self):
        updater._write_engine_state(last_upgrade=1000.0)
        self.assertFalse(updater.engines_due(now=1000 + 6 * DAY))
        self.assertTrue(updater.engines_due(now=1000 + 7 * DAY))

    def test_maybe_upgrade_skips_when_recent(self):
        updater._write_engine_state(last_upgrade=1000.0)
        with mock.patch("magpie.updater.upgrade_engines") as up:
            self.assertIsNone(updater.maybe_upgrade_engines(now=1000 + 2 * DAY))
        up.assert_not_called()
        with mock.patch("magpie.updater.upgrade_engines", return_value=True) as up:
            self.assertTrue(updater.maybe_upgrade_engines(now=1000 + 8 * DAY))
        up.assert_called_once()

    def test_successful_upgrade_is_recorded_and_modules_forgotten(self):
        sys.modules["yt_dlp"] = types.ModuleType("yt_dlp")
        sys.modules["yt_dlp.fake_sub"] = types.ModuleType("yt_dlp.fake_sub")
        with mock.patch("magpie.paths.is_ios", return_value=False), \
                mock.patch("subprocess.run", return_value=mock.Mock(returncode=0)):
            self.assertTrue(updater.upgrade_engines(log=lambda *_: None))
        self.assertFalse(updater.engines_due())
        self.assertNotIn("yt_dlp.fake_sub", sys.modules)

    def test_failed_upgrade_is_not_recorded(self):
        with mock.patch("magpie.paths.is_ios", return_value=False), \
                mock.patch("subprocess.run", return_value=mock.Mock(returncode=1)):
            self.assertFalse(updater.upgrade_engines(log=lambda *_: None))
        self.assertTrue(updater.engines_due())

    def test_failure_upgrade_once_a_day(self):
        self.assertTrue(updater.failure_upgrade_allowed(now=10 * DAY))
        updater.mark_failure_upgrade(now=10 * DAY)
        self.assertFalse(updater.failure_upgrade_allowed(now=11 * DAY - 1))
        self.assertTrue(updater.failure_upgrade_allowed(now=11 * DAY))

    def test_status_line(self):
        self.assertIn("已更新", updater.engine_status_line(True))
        self.assertIn("失敗", updater.engine_status_line(False))
        updater._write_engine_state(last_upgrade=1000.0)
        self.assertIn("3 天前更新過", updater.engine_status_line(None, now=1000 + 3 * DAY + 5))
        self.assertIn("今天更新過", updater.engine_status_line(None, now=1100))


class FailureRetryTest(OnPhone):
    def grab(self, engines_seq, upgrade_ok=True):
        """engines_seq：每次 load_engines 回傳的假引擎（第一次失敗、更新後第二次）。"""
        loads = iter(engines_seq)
        with mock.patch("magpie.core.load_engines", side_effect=lambda: next(loads)), \
                mock.patch("magpie.updater.upgrade_engines", return_value=upgrade_ok) as up, \
                mock.patch("magpie.updater.maybe_auto_update", return_value=None), \
                mock.patch("magpie.cli._open_url"):
            code, out = run(cli.cmd_grab, ["https://youtu.be/x"], is_online=online, engines=None,
                            shortcut_version=shortcut.CURRENT_VERSION)
        return code, out, up

    def test_failed_download_upgrades_engines_and_retries(self):
        bad = {"ytdlp": FakeEngine("ytdlp", error="Unsupported URL")}
        good = {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}
        code, out, up = self.grab([bad, good])
        up.assert_called_once()
        self.assertEqual(code, 0)
        self.assertIn("先更新下載引擎", out)
        notice = shortcut.notice_file().read_text(encoding="utf-8")
        self.assertIn("存進照片", notice)
        self.assertIn("更新下載引擎後重試成功", notice)

    def test_only_once_a_day(self):
        updater.mark_failure_upgrade()
        bad = {"ytdlp": FakeEngine("ytdlp", error="Unsupported URL")}
        code, out, up = self.grab([bad])
        up.assert_not_called()
        self.assertEqual(code, 1)

    def test_upgrade_failed_keeps_first_result(self):
        bad = {"ytdlp": FakeEngine("ytdlp", error="Unsupported URL")}
        code, out, up = self.grab([bad], upgrade_ok=False)
        up.assert_called_once()
        self.assertEqual(code, 1)
        self.assertFalse(updater.failure_upgrade_allowed())   # 試過了，今天不再試

    def test_fake_engines_never_upgrade(self):
        with mock.patch("magpie.updater.upgrade_engines") as up, mock.patch("magpie.cli._open_url"):
            run(cli.cmd_grab, ["https://youtu.be/x"], is_online=online,
                engines={"ytdlp": FakeEngine("ytdlp", error="壞掉了")})
        up.assert_not_called()


class DirectTapEngineTest(OnPhone):
    def test_tap_skips_pip_when_recent(self):
        updater._write_engine_state(last_upgrade=__import__("time").time() - 2 * DAY)
        with mock.patch("magpie.updater.update_app", return_value=(False, "已經是最新版 v0.5.1")), \
                mock.patch("magpie.updater.upgrade_engines") as up, \
                mock.patch("magpie.updater.maybe_auto_update", return_value=None), \
                mock.patch("magpie.cli._open_url"):
            run(cli.cmd_grab, [""], is_online=online, shortcut_version=shortcut.CURRENT_VERSION)
        up.assert_not_called()
        self.assertIn("2 天前更新過", shortcut.notice_file().read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
