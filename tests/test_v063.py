"""v0.6.3：捷徑第 3 版（新連結放上 README 前不提醒）、doctor 檢查捷徑有沒有拿走檔案、直接按捷徑放回「未存進照片」。"""
import io
import os
import time
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, TempHome
from tests.test_core_cli import OnPhone
from tests.test_v050 import JPEG, online

from magpie import cli, core, paths, shortcut


def offline():
    return False


class ShortcutVersionTest(TempHome):
    def test_v3_command(self):
        self.assertEqual(shortcut.CURRENT_VERSION, 3)
        self.assertIn("--shortcut-version 3 ", shortcut.COMMAND)

    def test_no_nag_until_link_is_on_readme(self):
        # README 的連結還是第 2 版時，第 2 版的人不會被叫去重新加入（加了也還是第 2 版）
        with mock.patch.object(shortcut, "LINK_VERSION", 2):
            self.assertFalse(shortcut.outdated(2))
            self.assertTrue(shortcut.outdated(1))
            self.assertIn("不用重新加入", shortcut.shortcut_status_line(2))
        with mock.patch.object(shortcut, "LINK_VERSION", 3):
            self.assertTrue(shortcut.outdated(2))
            self.assertFalse(shortcut.outdated(3))

    def test_latest_version_reads_both_from_disk(self):
        f = Path(paths.home()) / "shortcut.py"
        f.write_text("CURRENT_VERSION = 4\nLINK_VERSION = 3\n", encoding="utf-8")
        self.assertEqual(shortcut.latest_version(f), 3)

    def test_link_version_never_ahead(self):
        self.assertLessEqual(shortcut.LINK_VERSION, shortcut.CURRENT_VERSION)

    def test_docs_explain_v3(self):
        text = (ROOT / "docs" / "捷徑設定.md").read_text(encoding="utf-8")
        for must in ("第 3 版", "Error If Not Found", "Continue", "LINK_VERSION"):
            self.assertIn(must, text)


def put(folder, name, age=0, data=JPEG):
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / name
    p.write_bytes(data)
    if age:
        t = time.time() - age
        os.utime(str(p), (t, t))
    return p


class LeftoverTest(TempHome):
    def test_stash_is_logged_without_names(self):
        put(paths.inbox(), "secret name.jpg")
        self.assertEqual(core.stash_inbox(), 1)
        log = core.leftover_log()
        self.assertEqual(log[-1]["count"], 1)
        self.assertNotIn("secret", str(log))

    def test_restore_newest_first_with_limit(self):
        left = paths.downloads() / core.LEFTOVER_DIR
        for i in range(5):
            put(left, f"p{i}.jpg", age=(5 - i) * 60)          # p4 最新
        put(left, "song.m4a", data=b"a")                       # 照片收不了的不動
        moved, rest = core.restore_leftovers(limit=3)
        self.assertEqual((moved, rest), (3, 2))
        self.assertEqual(sorted(p.name for p in paths.inbox().iterdir()), ["p2.jpg", "p3.jpg", "p4.jpg"])
        self.assertTrue((left / "song.m4a").exists())

    def test_restore_nothing(self):
        self.assertEqual(core.restore_leftovers(), (0, 0))


class DoctorShortcutCheckTest(TempHome):
    def test_all_good(self):
        self.assertIn("✓", cli.shortcut_check_lines()[0])

    def test_stuck_inbox(self):
        put(paths.inbox(), "a.jpg", age=3600)
        text = "\n".join(cli.shortcut_check_lines())
        self.assertIn("放了超過 10 分鐘", text)
        self.assertIn("Error If Not Found", text)
        self.assertNotIn("a.jpg", text)

    def test_recent_leftover(self):
        core._note_leftover(2)
        text = "\n".join(cli.shortcut_check_lines())
        self.assertIn("沒把檔案拿走", text)
        self.assertIn("2 個", text)

    def test_old_leftover_ignored(self):
        core._note_leftover(2, now=time.time() - 30 * 86400)
        self.assertIn("✓", cli.shortcut_check_lines()[0])

    def test_doctor_prints_it(self):
        core._note_leftover(1)
        with mock.patch("magpie.engines.load_engines", return_value={}):
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.cmd_doctor(check_network=False)
        self.assertIn("沒把檔案拿走", buf.getvalue())


class DirectTapRestoreTest(OnPhone):
    def tap(self, is_online=online):
        with mock.patch("magpie.cli._open_url"), \
                mock.patch("magpie.updater.update_app", return_value=(False, "已經是最新版 v0.6.3")), \
                mock.patch("magpie.updater.maybe_upgrade_engines", return_value=None), \
                mock.patch("magpie.updater.mark_checked"), \
                mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            with redirect_stdout(io.StringIO()):
                code = cli.cmd_grab([""], shortcut_version=3, is_online=is_online)
        return code, shortcut.notice_file().read_text(encoding="utf-8")

    def test_tap_puts_leftovers_back(self):
        put(paths.downloads() / core.LEFTOVER_DIR, "old.jpg")
        put(paths.inbox(), "just_left.jpg")                   # 上一次剛沒存到的：先被移走，再一起放回來
        code, notice = self.tap()
        self.assertEqual(code, 0)
        self.assertEqual(sorted(p.name for p in paths.inbox().iterdir()), ["just_left.jpg", "old.jpg"])
        self.assertIn("放回來，這次一起存", notice)
        self.assertNotIn("上次有", notice)                    # 已經放回來了，不再說「上次沒存」
        self.assertNotIn("要下載：", notice)

    def test_tap_offline_still_puts_back(self):
        put(paths.downloads() / core.LEFTOVER_DIR, "old.jpg")
        code, notice = self.tap(is_online=offline)
        self.assertEqual([p.name for p in paths.inbox().iterdir()], ["old.jpg"])
        self.assertIn("放回來", notice)
        self.assertIn("沒有網路", notice)

    def test_tap_without_leftovers_unchanged(self):
        code, notice = self.tap()
        self.assertNotIn("放回來", notice)
        self.assertIn("要下載：", notice)

    def test_share_does_not_restore(self):
        from tests.test_core_cli import FakeEngine
        put(paths.downloads() / core.LEFTOVER_DIR, "old.jpg")
        with mock.patch("magpie.cli._open_url"), mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            with redirect_stdout(io.StringIO()):
                cli.cmd_grab(["https://youtu.be/x"], shortcut_version=3, is_online=online,
                             engines={"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])})
        self.assertTrue((paths.downloads() / core.LEFTOVER_DIR / "old.jpg").exists())
