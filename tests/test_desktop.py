"""電腦版：背景下載（不需要螢幕）、桌面圖示設定；有 tkinter 和螢幕時再開真的視窗檢查。"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, TempHome
from tests.test_core_cli import FakeEngine

from magpie import desktop, paths, queue
from magpie.gui import Worker


def online():
    return True


def drain(worker):
    out = []
    while not worker.messages.empty():
        out.append(worker.messages.get_nowait())
    return out


class WorkerTest(TempHome):
    def setUp(self):
        super().setUp()
        p = mock.patch("magpie.updater.maybe_auto_update", return_value=None)
        p.start()
        self.addCleanup(p.stop)

    def test_download_in_background_goes_to_downloads(self):
        w = Worker(engines={"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}, is_online=online)
        w.submit("grab", "https://youtu.be/x")
        self.assertTrue(w.wait(10))
        logs = [d for k, d in drain(w) if k == "log"]
        self.assertTrue(any("✓" in m for m in logs), logs)
        self.assertEqual(len(list((paths.downloads() / "youtube").iterdir())), 1)
        self.assertEqual(list(paths.inbox().iterdir()), [])          # 電腦上不用照片待存區

    def test_offline_then_queue_button(self):
        engines = {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}
        w = Worker(engines=engines, is_online=lambda: False)
        w.submit("grab", "https://youtu.be/x")
        w.wait(10)
        self.assertEqual(queue.due(), ["https://youtu.be/x"])
        w.is_online = online
        w.submit("queue")
        w.wait(10)
        self.assertEqual(queue.due(), [])
        self.assertEqual(engines["ytdlp"].calls, 1)

    def test_errors_do_not_kill_worker(self):
        w = Worker(engines={}, is_online=online)
        with mock.patch("magpie.cli.cmd_grab", side_effect=RuntimeError("boom")):
            w.submit("grab", "https://youtu.be/x")
            w.wait(10)
        self.assertTrue(any("程式錯誤" in str(d) for _, d in drain(w)))
        w2 = {"ytdlp": FakeEngine("ytdlp", files=["b.mp4"])}
        w.engines = w2
        w.submit("grab", "https://youtu.be/y")
        self.assertTrue(w.wait(10))
        self.assertEqual(w2["ytdlp"].calls, 1)

    def test_several_jobs_in_a_row(self):
        e = FakeEngine("ytdlp", files=["a.mp4"])
        w = Worker(engines={"ytdlp": e}, is_online=online)
        for i in range(3):
            w.submit("grab", f"https://youtu.be/{i}")
        self.assertTrue(w.wait(15))
        self.assertEqual(e.calls, 3)
        self.assertEqual(w.pending, 0)


class DesktopTest(TempHome):
    def test_icons_exist(self):
        self.assertTrue(desktop.ICON_ICO.is_file())
        self.assertTrue(desktop.ICON_PNG.is_file())
        self.assertEqual(desktop.ICON_ICO.read_bytes()[:4], b"\x00\x00\x01\x00")      # 真的是 .ico
        self.assertEqual(desktop.ICON_PNG.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_shortcut_points_to_this_folder(self):
        env = desktop.shortcut_env(ROOT)
        self.assertIn(str(ROOT / "run.py"), env["MAGPIE_LNK_ARGS"])
        self.assertTrue(env["MAGPIE_LNK_ARGS"].endswith(" gui"))
        self.assertEqual(env["MAGPIE_LNK_ICON"], str(ROOT / "assets" / "magpie.ico"))
        self.assertTrue(Path(env["MAGPIE_LNK_TARGET"]).exists())

    def test_marker_check(self):
        self.assertFalse(desktop.shortcuts_ok())
        lnk = self.home / "Magpie.lnk"
        lnk.write_bytes(b"x")
        from magpie import jsonfile
        jsonfile.write(self.home / desktop.MARKER, {"shortcuts": [str(lnk)], "target": str(desktop.gui_python())})
        self.assertFalse(desktop.shortcuts_ok())                    # v0.2.0 的舊捷徑（沒有程式 ID）：要重建
        jsonfile.write(self.home / desktop.MARKER, {"shortcuts": [str(lnk)], "target": str(desktop.gui_python()),
                                                    "version": desktop.MARKER_VERSION})
        self.assertTrue(desktop.shortcuts_ok())
        lnk.unlink()
        self.assertFalse(desktop.shortcuts_ok())                    # 圖示被刪掉：下次打開會重建

    def test_non_windows_does_not_try_powershell(self):
        if sys.platform.startswith("win"):
            self.skipTest("Windows 上會真的建立圖示")
        with mock.patch("subprocess.run") as run:
            self.assertEqual(desktop.create_shortcuts(out=lambda *_: None), [])
            run.assert_not_called()

    @unittest.skipUnless(sys.platform.startswith("win"), "只有 Windows 有捷徑檔（雲端 Windows 會跑）")
    def test_real_shortcut_can_be_pinned(self):
        """真的建一個捷徑（在暫存資料夾，不碰桌面）：圖示、參數、程式 ID 都要對，釘選到工作列才會正常。"""
        import subprocess
        folder = self.home / "lnk"
        folder.mkdir()
        msgs = []
        made = desktop.create_shortcuts(out=msgs.append, folders=[folder], remember=False)
        self.assertEqual(len(made), 1, msgs)
        self.assertFalse(any("⚠" in m or "✗" in m for m in msgs), msgs)
        self.assertFalse((self.home / desktop.MARKER).exists())      # 測試不記錄
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK);"
              "$s.TargetPath;$s.Arguments;$s.IconLocation")
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=dict(os.environ, LNK=made[0]),
                             stdout=subprocess.PIPE, text=True).stdout.splitlines()
        self.assertTrue(out[0].lower().endswith(("pythonw.exe", "python.exe")), out)
        self.assertIn("run.py", out[1])
        self.assertIn("magpie.ico", out[2])

    def test_launchers_present(self):
        bat = (ROOT / "Magpie.bat").read_bytes()
        self.assertIn(b"\r\n", bat)                                 # Windows 換行
        bat.decode("ascii")                                          # cmd 只吃得下 ASCII
        self.assertIn(b"run.py\" launch", bat)
        self.assertIn("run.py launch", (ROOT / "Magpie.command").read_text(encoding="utf-8"))


def _can_open_window():
    try:
        import tkinter
        r = tkinter.Tk()
        r.destroy()
        return True
    except Exception:
        return False


@unittest.skipUnless(os.environ.get("MAGPIE_GUI_TEST") == "1" and _can_open_window(),
                     "需要螢幕；雲端另外跑 run.py gui --selftest")
class WindowTest(unittest.TestCase):
    def test_selftest(self):
        from magpie import gui
        self.assertEqual(gui.selftest(out=lambda *_: None), 0)


if __name__ == "__main__":
    unittest.main()
