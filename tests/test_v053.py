"""v0.5.3：沒 ffmpeg 直接抓單一檔、分段同時下載、自動補下載離線佇列、副標題跟著視窗寬度、
開視窗前不 import yt-dlp、輸入框點進去游標放最後。"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, TempHome
from tests.test_core_cli import FakeEngine

from magpie import gui, queue
from magpie.engines import Job, ytdlp
from magpie.gui import Worker


def drain(worker):
    out = []
    while not worker.messages.empty():
        out.append(worker.messages.get_nowait())
    return out


class NoFfmpegTest(unittest.TestCase):
    def test_wants_separate(self):
        cfg = {"merge_hd": True, "audio_only": False}
        self.assertTrue(ytdlp.wants_separate(cfg, ffmpeg=True))
        self.assertFalse(ytdlp.wants_separate(cfg, ffmpeg=False))             # 沒 ffmpeg：一開始就抓單一檔
        self.assertFalse(ytdlp.wants_separate({"merge_hd": False}, ffmpeg=True))
        self.assertFalse(ytdlp.wants_separate({"audio_only": True}, ffmpeg=True))

    def test_has_ffmpeg(self):
        with mock.patch("magpie.paths.is_ios", return_value=False):
            with mock.patch("shutil.which", return_value=None):
                self.assertFalse(ytdlp.has_ffmpeg())
            with mock.patch("shutil.which", return_value="/usr/bin/ffmpeg"):
                self.assertTrue(ytdlp.has_ffmpeg())
        with mock.patch("magpie.paths.is_ios", return_value=True), mock.patch("shutil.which", return_value=None):
            self.assertTrue(ytdlp.has_ffmpeg())                                 # a-Shell 內建：照舊合成、失敗再抓單一檔

    def _job(self, tmp, logs):
        from magpie import sites
        site = sites.detect("https://youtu.be/x")
        return Job(url="https://youtu.be/x", site=site, workdir=Path(tmp), cfg={"merge_hd": True},
                   cookiefile=None, log=logs.append)

    def test_download_once_without_ffmpeg(self):
        """沒有 ffmpeg：只叫 yt-dlp 一次，格式不會要求分開的影像 + 聲音。"""
        with tempfile.TemporaryDirectory(prefix="magpie_test_") as tmp:
            logs = []
            job = self._job(tmp, logs)
            clip = Path(tmp) / "a [x].mp4"
            clip.write_bytes(b"x")
            calls = []

            def fake_run(j, separate):
                calls.append(separate)
                return {"title": "t"}, [clip]
            with mock.patch.object(ytdlp, "available", return_value=(True, "test")), \
                    mock.patch.object(ytdlp, "has_ffmpeg", return_value=False), \
                    mock.patch.object(ytdlp, "_run", side_effect=fake_run):
                out = ytdlp.download(job)
            self.assertEqual(calls, [False])
            self.assertEqual([d.path for d in out], [clip])
            self.assertTrue(any("沒有 ffmpeg" in m for m in logs), logs)
            self.assertNotIn("+", ytdlp.build_options(job, separate=False)["format"])

    def test_with_ffmpeg_still_separate(self):
        with tempfile.TemporaryDirectory(prefix="magpie_test_") as tmp:
            logs = []
            job = self._job(tmp, logs)
            clip = Path(tmp) / "a [x].mp4"
            clip.write_bytes(b"x")
            calls = []

            def fake_run(j, separate):
                calls.append(separate)
                return {"title": "t"}, [clip]
            with mock.patch.object(ytdlp, "available", return_value=(True, "test")), \
                    mock.patch.object(ytdlp, "has_ffmpeg", return_value=True), \
                    mock.patch.object(ytdlp, "_run", side_effect=fake_run):
                ytdlp.download(job)
            self.assertEqual(calls, [True])
            self.assertFalse(any("沒有 ffmpeg" in m for m in logs))

    def test_concurrent_fragments(self):
        with tempfile.TemporaryDirectory(prefix="magpie_test_") as tmp:
            opts = ytdlp.build_options(self._job(tmp, []))
            self.assertEqual(opts["concurrent_fragment_downloads"], ytdlp.FRAGMENTS)
            self.assertTrue(2 <= ytdlp.FRAGMENTS <= 8)


class AutoQueueTest(TempHome):
    def setUp(self):
        super().setUp()
        p = mock.patch("magpie.updater.maybe_auto_update", return_value=None)
        p.start()
        self.addCleanup(p.stop)

    def test_offline_does_nothing_quietly(self):
        queue.add("https://youtu.be/x")
        e = FakeEngine("ytdlp", files=["a.mp4"])
        w = Worker(engines={"ytdlp": e}, is_online=lambda: False)
        self.assertTrue(w.auto_queue())
        self.assertTrue(w.wait(10))
        msgs = drain(w)
        self.assertEqual([k for k, _ in msgs], ["start", "idle"])          # 畫面上不多一行
        self.assertEqual(e.calls, 0)
        self.assertEqual(queue.due(), ["https://youtu.be/x"])
        self.assertFalse(w.checking)

    def test_empty_queue_does_nothing(self):
        w = Worker(engines={}, is_online=lambda: True)
        w.auto_queue()
        self.assertTrue(w.wait(10))
        self.assertEqual([k for k, _ in drain(w)], ["start", "idle"])

    def test_online_downloads_queue(self):
        queue.add("https://youtu.be/x")
        e = FakeEngine("ytdlp", files=["a.mp4"])
        w = Worker(engines={"ytdlp": e}, is_online=lambda: True)
        w.auto_queue()
        self.assertTrue(w.wait(10))
        msgs = drain(w)
        self.assertTrue(any(k == "log" and d.startswith("↻") for k, d in msgs), msgs)
        self.assertEqual(msgs[-1][0], "done")
        self.assertEqual(e.calls, 1)
        self.assertEqual(queue.due(), [])

    def test_failed_link_not_retried_every_minute(self):
        """一直失敗的連結：同一次連線只自動試一次；斷線再連上才再試。"""
        from magpie.engines import EngineError
        queue.add("https://youtu.be/x")
        e = FakeEngine("ytdlp", error=EngineError("Video unavailable"))
        state = {"up": True}
        w = Worker(engines={"ytdlp": e}, is_online=lambda: state["up"])
        for _ in range(3):
            w.auto_queue()
            self.assertTrue(w.wait(10))
        first = e.calls
        self.assertGreaterEqual(first, 1)
        state["up"] = False
        w.auto_queue()
        w.wait(10)
        self.assertEqual(e.calls, first)
        state["up"] = True
        w.auto_queue()
        w.wait(10)
        self.assertGreater(e.calls, first)

    def test_not_queued_while_busy(self):
        w = Worker(engines={}, is_online=lambda: True)
        with w._lock:
            w.pending += 1                       # 假裝有下載在跑
        try:
            self.assertFalse(w.auto_queue())
        finally:
            with w._lock:
                w.pending -= 1


class StartupImportTest(unittest.TestCase):
    def test_no_yt_dlp_import_before_window(self):
        """engines_missing、import gui / cli 都不會 import yt_dlp（它很大，開視窗會慢一兩秒）。"""
        code = ("import sys; from magpie import desktop, gui, cli; m = desktop.engines_missing(); "
                "print('LOADED' if 'yt_dlp' in sys.modules or 'gallery_dl' in sys.modules else 'CLEAN'); print(m)")
        out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        text = out.stdout.decode("utf-8", "replace")
        self.assertEqual(out.returncode, 0, out.stderr.decode("utf-8", "replace"))
        self.assertIn("CLEAN", text)

    def test_engines_missing_uses_find_spec(self):
        from magpie import desktop
        with mock.patch("importlib.util.find_spec", return_value=None):
            self.assertEqual(desktop.engines_missing(), ["yt-dlp", "gallery-dl"])
        with mock.patch("importlib.util.find_spec", return_value=object()):
            self.assertEqual(desktop.engines_missing(), [])


class SubtitleWrapTest(unittest.TestCase):
    def test_follows_width(self):
        self.assertEqual(gui.subtitle_wrap(980, 100), 880)
        self.assertEqual(gui.subtitle_wrap(720, 100), 620)
        self.assertEqual(gui.subtitle_wrap(100, 100), 200)                  # 不會變成 0 或負的


def _can_open_window():
    try:
        import tkinter
        r = tkinter.Tk()
        r.destroy()
        return True
    except Exception:
        return False


@unittest.skipUnless(_can_open_window(), "需要螢幕（雲端另外跑 run.py gui --selftest，也會檢查）")
class CursorEndTest(unittest.TestCase):
    def test_focus_puts_cursor_at_end(self):
        import tkinter as tk
        from tkinter import ttk
        root = tk.Tk()
        try:
            gui.install_cursor_end(root)
            boxes = [ttk.Entry(root), tk.Entry(root), ttk.Combobox(root, values=["a"]), tk.Spinbox(root)]
            for b in boxes:
                b.pack()
            root.update()
            for b in boxes:
                b.delete(0, "end")
                b.insert(0, "https://youtu.be/abc")
                b.icursor(0)
                b.selection_range(0, "end")
                b.event_generate("<FocusIn>")
                root.update()
                self.assertEqual(b.index("insert"), len("https://youtu.be/abc"), type(b).__name__)
                self.assertFalse(b.selection_present(), type(b).__name__)
        finally:
            root.destroy()

    def test_original_bindings_kept(self):
        """add="+"：不蓋掉 Tk 原本的 FocusIn 行為。"""
        import tkinter as tk
        root = tk.Tk()
        try:
            before = root.bind_class("Entry", "<FocusIn>")
            gui.install_cursor_end(root)
            after = root.bind_class("Entry", "<FocusIn>")
            if before:
                self.assertIn(before.strip(), after)
            self.assertTrue(after)
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
