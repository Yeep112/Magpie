"""v0.3.0：最近下載、Telegram 通知、Python 版本提醒、一行安裝、彎引號、工作列右鍵選單、Mac 的 .app。"""
import io
import json
import os
import plistlib
import re
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, TempHome
from tests.test_core_cli import FakeEngine, OnPhone

from magpie import cli, config, core, desktop, history, notify, sites


def online():
    return True


def run(fn, *a, **kw):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = fn(*a, **kw)
    return code, buf.getvalue()


class FakeTelegram:
    """假的 Telegram：記下傳了什麼，回傳設定好的資料。"""

    def __init__(self, chat_id="12345", ok=True):
        self.chat_id, self.ok, self.sent = chat_id, ok, []

    def __call__(self, url, data):
        method = url.rsplit("/", 1)[1]
        if method == "getUpdates":
            if not self.chat_id:
                return {"ok": True, "result": []}
            return {"ok": True, "result": [{"message": {"chat": {"id": int(self.chat_id)}, "text": "hi"}}]}
        self.sent.append(data.decode("utf-8"))
        return {"ok": self.ok}


class HistoryTest(TempHome):
    def test_add_and_recent_newest_first(self):
        history.add([core.Result(url="https://a", site="youtube", status="ok", files=["/x/a.mp4"], message="完成")])
        history.add([core.Result(url="https://b", site="weverse", status="need_login", message="需要登入\n細節")])
        items = history.recent()
        self.assertEqual([i["url"] for i in items], ["https://b", "https://a"])
        self.assertEqual(items[0]["message"], "需要登入")             # 只留第一行
        self.assertIn("a.mp4", history.describe(items[1]))
        self.assertIn("🔒", history.describe(items[0]))

    def test_keeps_at_most_max_items(self):
        rs = [core.Result(url=f"https://x/{i}", site="x", status="ok") for i in range(history.MAX_ITEMS + 20)]
        history.add(rs)
        self.assertEqual(len(history.load()), history.MAX_ITEMS)

    def test_broken_file(self):
        (self.home / "history.json").write_text("{oops", encoding="utf-8")
        self.assertEqual(history.load(), [])

    def test_cli_history(self):
        self.assertIn("還沒有", run(cli.cmd_history)[1])
        history.add([core.Result(url="https://a", site="youtube", status="ok")])
        code, out = run(cli.main, ["history", "5"])
        self.assertEqual(code, 0)
        self.assertIn("youtube", out)


class GrabRecordsTest(OnPhone):
    def test_grab_writes_history_and_notifies(self):
        cfg = config.set_values(config.load(), ["telegram_token=T", "telegram_chat_id=1"])
        config.save(cfg)
        engines = {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}
        with mock.patch("magpie.updater.maybe_auto_update", return_value=None), \
                mock.patch("magpie.notify.send", return_value=True) as send:
            run(cli.cmd_grab, ["https://youtu.be/x"], is_online=online, engines=engines)
        self.assertEqual(history.recent()[0]["status"], "ok")
        send.assert_called_once()
        self.assertIn("1/1", send.call_args[0][1])

    def test_offline_records_history_but_no_notification(self):
        cfg = config.set_values(config.load(), ["telegram_token=T", "telegram_chat_id=1"])
        config.save(cfg)
        with mock.patch("magpie.notify.send") as send:
            run(cli.cmd_grab, ["https://youtu.be/x"], is_online=lambda: False, engines={})
        send.assert_not_called()
        self.assertEqual(history.recent()[0]["status"], "queued")


class TelegramTest(TempHome):
    def test_setup_finds_chat_and_sends_test(self):
        tg = FakeTelegram()
        code, out = run(cli.cmd_telegram, ["123:ABC"], opener=tg)
        self.assertEqual(code, 0)
        cfg = config.load()
        self.assertEqual(cfg["telegram_chat_id"], "12345")
        self.assertTrue(notify.enabled(cfg))
        self.assertEqual(len(tg.sent), 1)
        self.assertNotIn("123:ABC", out)                             # token 不印在畫面上

    def test_setup_without_message_to_bot(self):
        code, out = run(cli.cmd_telegram, ["123:ABC"], opener=FakeTelegram(chat_id=""))
        self.assertEqual(code, 1)
        self.assertFalse(notify.enabled(config.load()))

    def test_off(self):
        run(cli.cmd_telegram, ["123:ABC"], opener=FakeTelegram())
        run(cli.cmd_telegram, ["off"])
        self.assertFalse(notify.enabled(config.load()))

    def test_token_hidden_in_config_listing(self):
        config.save(config.set_values(config.load(), ["telegram_token=SECRET123"]))
        self.assertNotIn("SECRET123", run(cli.cmd_config, [])[1])

    def test_send_never_raises(self):
        cfg = {"telegram_token": "T", "telegram_chat_id": "1"}

        def boom(url, data):
            raise OSError("offline")
        self.assertFalse(notify.send(cfg, "x", opener=boom))
        self.assertFalse(notify.send({}, "x"))

    def test_summary(self):
        rs = [core.Result(url="https://a", site="youtube", status="ok", files=["a", "b"]),
              core.Result(url="https://b", site="weverse", status="need_login")]
        text = notify.summary(rs)
        self.assertIn("1/2", text)
        self.assertIn("2 個檔案", text)
        self.assertIn("🔒", text)


class MiscTest(TempHome):
    def test_doctor_warns_old_python(self):
        with mock.patch.object(cli.sys, "version_info", (3, 9, 18)):
            out = run(cli.cmd_doctor, check_network=False)[1]
        self.assertIn("Python 版本太舊", out)

    def test_curly_quotes(self):
        self.assertEqual(sites.extract_urls("“https://youtu.be/abc?si=1&t=2”"), ["https://youtu.be/abc?si=1&t=2"])
        self.assertEqual(sites.extract_urls("‘https://pin.it/x’"), ["https://pin.it/x"])

    def test_one_line_install_is_valid_python(self):
        """README 和 install.py 裡給 a-Shell 的一行安裝指令：python -c 後面的程式要能編譯，而且指向 main 的 install.py。"""
        for path in (ROOT / "README.md", ROOT / "install.py"):
            text = path.read_text(encoding="utf-8")
            m = re.search(r'python -c "([^"]+)"', text)
            self.assertIsNotNone(m, path.name)
            compile(m.group(1), "<one-liner>", "exec")
            self.assertIn("raw.githubusercontent.com/Yeep112/Magpie/main/install.py", m.group(1))
            self.assertNotIn("&& python install.py", text)            # a-Shell 不支援 &&

    def test_jump_tasks(self):
        tasks = desktop.jump_tasks(ROOT)
        self.assertEqual(len(tasks["titles"]), len(tasks["targets"]))
        self.assertEqual(len(tasks["titles"]), len(tasks["args"]))
        self.assertIn("下載剪貼簿裡的網址", tasks["titles"])
        self.assertTrue(any("--grab-clipboard" in a for a in tasks["args"]))
        env = desktop.shortcut_env(ROOT)
        self.assertEqual(json.loads(env["MAGPIE_JUMP_JSON"]), tasks)

    def test_old_v021_shortcuts_get_rebuilt(self):
        from magpie import jsonfile
        lnk = self.home / "Magpie.lnk"
        lnk.write_bytes(b"x")
        jsonfile.write(self.home / desktop.MARKER, {"shortcuts": [str(lnk)], "target": str(desktop.gui_python()),
                                                    "version": 2})
        self.assertFalse(desktop.shortcuts_ok())                      # v0.2.1 的捷徑沒有右鍵選單


@unittest.skipUnless(sys.platform.startswith("win"), "只有 Windows 有工作列右鍵選單（雲端 Windows 會跑）")
class JumpListWindowsTest(TempHome):
    def test_real_jump_list(self):
        test_id = "Yeep112.Magpie.Test"
        folder = self.home / "lnk"
        folder.mkdir()
        msgs = []
        try:
            made = desktop.create_shortcuts(out=msgs.append, folders=[folder], remember=False, app_id=test_id)
            self.assertEqual(len(made), 1, msgs)
            self.assertFalse(any("⚠" in m or "✗" in m for m in msgs), msgs)    # 程式 ID 和右鍵選單都成功
        finally:
            desktop.delete_jump_list(test_id)


class MacAppTest(unittest.TestCase):
    APP = ROOT / "Magpie.app" / "Contents"

    def test_bundle(self):
        with open(self.APP / "Info.plist", "rb") as f:
            info = plistlib.load(f)
        self.assertEqual(info["CFBundleExecutable"], "Magpie")
        self.assertTrue((self.APP / "MacOS" / info["CFBundleExecutable"]).is_file())
        self.assertTrue((self.APP / "Resources" / (info["CFBundleIconFile"] + ".icns")).is_file())
        self.assertEqual((self.APP / "Resources" / "magpie.icns").read_bytes()[:4], b"icns")
        import magpie
        self.assertEqual(info["CFBundleShortVersionString"], magpie.__version__)

    @unittest.skipIf(sys.platform.startswith("win"), "Windows 不看執行權限")
    def test_launcher_is_executable_and_finds_root(self):
        script = self.APP / "MacOS" / "Magpie"
        self.assertTrue(os.access(script, os.X_OK))
        import subprocess
        out = subprocess.run(["bash", str(script)], env=dict(os.environ, MAGPIE_APP_DRYRUN="1"),
                             stdout=subprocess.PIPE, text=True).stdout
        self.assertIn(f"ROOT={ROOT}", out)
        if sys.platform == "darwin":
            py = out.split("PY=", 1)[1].strip()
            self.assertTrue(py, "Mac 上找不到有 tkinter 的 Python")


if __name__ == "__main__":
    unittest.main()


class CleanupTest(TempHome):
    def make_tmp(self, name, age):
        import time as _t
        d = self.home / "tmp" / name
        d.mkdir(parents=True)
        (d / "x.part").write_bytes(b"x")
        old = _t.time() - age
        os.utime(d, (old, old))
        return d

    def test_old_leftovers_removed_recent_kept(self):
        old = self.make_tmp("old", 7200)
        new = self.make_tmp("new", 10)
        self.assertEqual(core.cleanup_tmp(), 1)
        self.assertFalse(old.exists())
        self.assertTrue(new.exists())                      # 可能是另一個正在下載的
        self.assertEqual(core.cleanup_tmp(max_age=0), 1)
        self.assertFalse(new.exists())

    def test_clean_command(self):
        self.make_tmp("a", 10)
        (self.home / "config.json.broken").write_text("x", encoding="utf-8")
        (self.home / "queue.json.tmp").write_text("x", encoding="utf-8")
        (self.home / "inbox").mkdir(exist_ok=True)
        (self.home / "inbox" / "keep.jpg").write_bytes(b"x")
        code, out = run(cli.main, ["clean"])
        self.assertEqual(code, 0)
        self.assertEqual(list((self.home / "tmp").iterdir()), [])
        self.assertFalse((self.home / "config.json.broken").exists())
        self.assertFalse((self.home / "queue.json.tmp").exists())
        self.assertTrue((self.home / "inbox" / "keep.jpg").exists())    # 待存照片不動
        self.assertIn("done", out)

    def test_grab_cleans_old_leftovers(self):
        old = self.make_tmp("crashed", 7200)
        with mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            run(cli.cmd_grab, ["https://youtu.be/x"], is_online=online,
                engines={"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])})
        self.assertFalse(old.exists())


class OtherUsersUpdateTest(TempHome):
    """其他使用者的電腦（下載 zip、沒有 git）：從你發佈的 main 自動更新。"""

    def zip_bytes(self, version):
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("Magpie-main/run.py", "print('new')\n")
            zf.writestr("Magpie-main/magpie/__init__.py", f'__version__ = "{version}"\n')
        return buf.getvalue()

    def test_inplace_update_while_running(self):
        from magpie import updater
        app = self.home / "Magpie-main"
        (app / "magpie").mkdir(parents=True)
        (app / "run.py").write_text("print('old')\n", encoding="utf-8")
        (app / "magpie" / "__init__.py").write_text('__version__ = "0.1.0"\n', encoding="utf-8")
        (app / "keep.txt").write_text("x", encoding="utf-8")
        self.assertEqual(updater.install_zip(self.zip_bytes("9.0.0"), app, inplace=True), "9.0.0")
        self.assertIn("new", (app / "run.py").read_text(encoding="utf-8"))
        self.assertTrue((app / "keep.txt").exists())
        self.assertFalse((self.home / "Magpie-main.new").exists())          # 暫存清掉了

    def test_startup_check_tells_user_to_restart(self):
        from magpie import updater
        app = self.home / "app"
        (app / "magpie").mkdir(parents=True)
        (app / "run.py").write_text("x", encoding="utf-8")
        (app / "magpie" / "__init__.py").write_text('__version__ = "0.0.1"\n', encoding="utf-8")

        def fetch(url, timeout=30):
            if url == updater.RELEASE_URL:
                return json.dumps({"version": "9.0.0", "notes": ["新東西"]}).encode("utf-8")
            return self.zip_bytes("9.0.0")
        said = []
        with mock.patch("magpie.updater.upgrade_engines", return_value=True):
            msg = updater.startup_check({"auto_update": True}, online, said.append, fetch=fetch, root=app)
        self.assertIn("9.0.0", msg)
        self.assertTrue(any("再打開" in s for s in said))
        said.clear()
        self.assertIsNone(updater.startup_check({"auto_update": True}, online, said.append, fetch=fetch, root=app))
        self.assertEqual(said, [])                                           # 今天已經檢查過了

    def test_owner_git_folder_never_self_updates(self):
        from magpie import updater
        (self.home / ".git").mkdir()
        said = []
        self.assertIsNone(updater.startup_check({"auto_update": True}, online, said.append,
                                                fetch=lambda *a, **k: b"{}", root=self.home))
        self.assertEqual(said, [])
