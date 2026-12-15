"""v0.6.2：通知說檔案在圖庫哪裡、上次沒存到的放最前面、YouTube JS 提醒換成中文、自動更新放在回到捷徑之後。"""
import io
from contextlib import redirect_stdout
from unittest import mock

from tests.helpers import TempHome
from tests.test_core_cli import FakeEngine, OnPhone
from tests.test_v050 import online

from magpie import cli, paths, shortcut, updater
from magpie.core import Result
from magpie.engines import ytdlp


def ok(n=1):
    return [Result(url="u", site="youtube", status="ok", message="ok")]


class NoticeTextTest(TempHome):
    def test_says_bottom_of_library(self):
        self.assertIn("✓ 存進照片：1 個檔案（在圖庫最下面）", shortcut.summarize(ok(), 1))

    def test_post_date_says_sorted_by_post_time(self):
        self.assertIn("（照貼文時間排在圖庫裡）", shortcut.summarize(ok(), 1, post_date=True))

    def test_stashed_comes_first(self):
        text = shortcut.summarize(ok(), 1, stashed=2)
        first = text.splitlines()[0]
        self.assertIn("上次有 2 個沒存進照片", first)
        self.assertIn("未存進照片", first)


class JsRuntimeWarningTest(TempHome):
    MSG = ("[youtube] No supported JavaScript runtime could be found. Only deno is enabled by default; "
           "to use another runtime add --js-runtimes RUNTIME[:PATH] to your command/config.")

    def test_replaced_by_one_chinese_line(self):
        lines = []
        logger = ytdlp._Logger(lines.append)
        logger.warning(self.MSG)
        logger.warning(self.MSG)                      # 同一次下載只說一次
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].strip().startswith("（提醒）"))   # 捷徑模式的畫面不顯示，只記在 log
        self.assertIn("JS 執行環境", lines[0])
        self.assertNotIn("JavaScript runtime", lines[0])

    def test_hidden_on_shortcut_screen(self):
        log = cli.ShortcutLog()
        try:
            with redirect_stdout(io.StringIO()) as buf:
                log(f"  （提醒）{ytdlp.JS_RUNTIME_NOTE}")
        finally:
            log.close()
        self.assertEqual(buf.getvalue(), "")
        self.assertIn("JS 執行環境", (paths.home() / "logs" / "shortcut.log").read_text(encoding="utf-8"))


class UpdateAfterReturnTest(OnPhone):
    def grab(self, upd_msg=None):
        order = []
        with mock.patch("magpie.cli._open_url", side_effect=lambda u: order.append("back")), \
                mock.patch("magpie.updater.maybe_auto_update",
                           side_effect=lambda *a, **k: order.append(("update", k.get("engines"))) or upd_msg):
            with redirect_stdout(io.StringIO()):
                cli.cmd_grab(["https://youtu.be/x"], shortcut_version=2, is_online=online,
                             engines={"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])})
        return order

    def test_update_runs_after_returning_without_pip(self):
        order = self.grab()
        self.assertEqual(order, ["back", ("update", False)])

    def test_update_note_shows_next_time(self):
        self.grab(upd_msg="已更新到 v9.9.9：\n  • 新功能")
        self.assertNotIn("9.9.9", shortcut.notice_file().read_text(encoding="utf-8"))   # 這次的通知早就顯示過了
        self.grab()
        notice = shortcut.notice_file().read_text(encoding="utf-8")
        self.assertIn("⇪ Magpie 已自動更新到 v9.9.9", notice)
        self.grab()                                                                  # 只說一次
        self.assertNotIn("9.9.9", shortcut.notice_file().read_text(encoding="utf-8"))

    def test_update_error_does_not_break(self):
        with mock.patch("magpie.cli._open_url") as back, \
                mock.patch("magpie.updater.maybe_auto_update", side_effect=OSError("斷線")):
            with redirect_stdout(io.StringIO()):
                code = cli.cmd_grab(["https://youtu.be/x"], shortcut_version=2, is_online=online,
                                    engines={"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])})
        self.assertEqual(code, 0)
        back.assert_called_once_with("shortcuts://")

    def test_not_shortcut_still_updates_inline(self):
        with mock.patch("magpie.updater.maybe_auto_update", return_value=None) as up:
            with redirect_stdout(io.StringIO()):
                cli.cmd_grab(["https://youtu.be/x"], is_online=online,
                             engines={"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])})
        up.assert_called_once()
        self.assertNotIn("engines", up.call_args.kwargs)


class UpdaterEnginesFlagTest(TempHome):
    def test_engines_false_skips_pip(self):
        with mock.patch("magpie.updater.update_app", return_value=(True, "已更新到 v9")), \
                mock.patch("magpie.updater.maybe_upgrade_engines") as pip:
            self.assertEqual(updater.maybe_auto_update({"auto_update": True}, lambda: True, engines=False),
                             "已更新到 v9")
        pip.assert_not_called()

    def test_note_round_trip(self):
        updater.remember_update("已更新到 v1.2.3：\n  • x")
        self.assertEqual(updater.pop_update_note(), "已更新到 v1.2.3")
        self.assertEqual(updater.pop_update_note(), "")
