"""v0.4.0：捷徑自己安裝 Magpie、捷徑版本提醒、給捷徑看的結果（notice.txt）。"""
import io
import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, TempHome, remove_tree
from tests.test_core_cli import FakeEngine, OnPhone

from magpie import cli, queue, shortcut
from magpie.core import Result


def online():
    return True


def offline():
    return False


def run(fn, *a, **kw):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = fn(*a, **kw)
    return code, buf.getvalue()


def split_command(url="https://youtu.be/x"):
    """把捷徑的指令照 a-Shell 的方式拆開（引號裡的空白和 ; 不拆）。"""
    return shlex.split(shortcut.COMMAND + url + '"')


def repo_zip():
    """把這個 repo 的程式包成 GitHub main.zip 的樣子（最上層一個資料夾）。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for path in [ROOT / "run.py"] + list((ROOT / "magpie").rglob("*.py")):
            zf.write(path, "Magpie-main/" + path.relative_to(ROOT).as_posix())
    return buf.getvalue()


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class ShortcutCommandTest(unittest.TestCase):
    def test_command_shape(self):
        parts = split_command()
        self.assertEqual(parts[:2], ["python", "-c"])
        self.assertEqual(parts[2], shortcut.BOOTSTRAP)
        self.assertEqual(parts[3:], ["--shortcut", "--shortcut-version", str(shortcut.CURRENT_VERSION),
                                     "https://youtu.be/x"])
        compile(parts[2], "<shortcut>", "exec")
        for bad in ("&&", "\n", '"'):                         # a-Shell 不支援 &&、換行；引號只能在外面
            self.assertNotIn(bad, shortcut.BOOTSTRAP)
        self.assertIn(shortcut.INSTALL_URL, shortcut.BOOTSTRAP)
        self.assertTrue(shortcut.INSTALL_URL.startswith("https://raw.githubusercontent.com/Yeep112/Magpie/main/"))

    def test_docs_use_the_same_commands(self):
        """docs/捷徑設定.md 裡給人複製的指令要和程式裡的一模一樣（改了一邊忘了另一邊會出錯）。"""
        text = (ROOT / "docs" / "捷徑設定.md").read_text(encoding="utf-8")
        self.assertIn(shortcut.COMMAND, text)
        self.assertIn(shortcut.CLEAN_COMMAND, text)
        self.assertIn(shortcut.NOTICE_COMMAND, text)
        self.assertIn(f"第 {shortcut.CURRENT_VERSION} 版", text)
        for must in ("Keep going after an error", "output", "Select Variable", "Choose from List",
                     "Select Multiple", "Select All Initially", "Count"):
            self.assertIn(must, text)
        self.assertNotIn("Shell Result", text)                # a-Shell 的結果變數實際叫 output

    def test_readme_explains_shortcut_and_update_page(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## 安裝", text)                           # UPDATE_PAGE 指到這一段
        self.assertTrue(shortcut.UPDATE_PAGE.endswith("#安裝"))
        self.assertIn("自動安裝", text)
        guide = text[text.index("## 給其他人用"):text.index("## 怎麼更新")]
        self.assertIn("iPhone 第一次使用", guide)                # 給別人看的安裝教學
        self.assertIn("a-Shell", guide)
        self.assertRegex(guide, r"https://www\.icloud\.com/shortcuts/[0-9a-f]{32}")

    def test_bootstrap_runs_installed_magpie_offline(self):
        """已經裝好時，指令直接跑手機上的 run.py（不連網）。"""
        tmp = Path(tempfile.mkdtemp(prefix="magpie_test_"))
        try:
            app = tmp / "Documents" / "Magpie" / "app"
            with zipfile.ZipFile(io.BytesIO(repo_zip())) as zf:
                for name in zf.namelist():
                    dest = app / name.split("/", 1)[1]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(zf.read(name))
            env = dict(os.environ, HOME=str(tmp), USERPROFILE=str(tmp), PYTHONIOENCODING="utf-8")
            env.pop("MAGPIE_HOME", None)
            r = subprocess.run([sys.executable, "-c", shortcut.BOOTSTRAP, "version"], env=env,
                               capture_output=True, timeout=60)
            out = r.stdout.decode("utf-8", "replace")
            self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
            self.assertIn("Magpie v", out)
        finally:
            remove_tree(tmp)


class BootstrapInstallTest(TempHome):
    """還沒裝 Magpie：指令下載 install.py → 裝好 → 接著用捷徑的參數執行。網路用假的。"""

    def setUp(self):
        super().setUp()
        self.fake_home = Path(self._tmp) / "userhome"
        os.environ["MAGPIE_HOME"] = str(self.fake_home / "Documents" / "Magpie")
        self.magpie = Path(os.environ["MAGPIE_HOME"])

    def bootstrap(self, argv, urlopen):
        code_globals = {"__name__": "__main__"}
        env = {"HOME": str(self.fake_home), "USERPROFILE": str(self.fake_home)}
        with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", urlopen), \
                mock.patch.object(sys, "argv", ["-c"] + argv), \
                mock.patch.object(sys, "path", list(sys.path)), \
                mock.patch("magpie.updater.upgrade_engines", return_value=True), \
                mock.patch("magpie.cli._open_url") as back:
            buf = io.StringIO()
            with redirect_stdout(buf):
                try:
                    exec(shortcut.BOOTSTRAP, code_globals)
                    code = 0
                except SystemExit as e:
                    code = e.code
        return code, buf.getvalue(), back

    def test_first_run_installs_then_continues(self):
        install_src = (ROOT / "install.py").read_bytes()

        def urlopen(req, timeout=None):
            url = req if isinstance(req, str) else req.full_url
            if url == shortcut.INSTALL_URL:
                return FakeResponse(install_src)
            if url.endswith("main.zip"):
                return FakeResponse(repo_zip())
            raise AssertionError(url)

        code, out, _ = self.bootstrap(["version"], urlopen)
        self.assertEqual(code, 0, out)
        self.assertTrue((self.magpie / "app" / "run.py").is_file())
        self.assertIn("安裝好了", out)
        self.assertIn("接著下載捷徑傳來的網址", out)
        self.assertIn("Magpie v", out)                       # setup 之後接著跑了捷徑給的參數

    def test_first_run_offline_remembers_link(self):
        install_src = (ROOT / "install.py").read_bytes()

        def urlopen(req, timeout=None):
            url = req if isinstance(req, str) else req.full_url
            if url == shortcut.INSTALL_URL:
                return FakeResponse(install_src)              # 假設 install.py 拿到了，但 zip 下載到一半斷線
            raise OSError("network is unreachable")

        with mock.patch("os.system") as system:
            code, out, _ = self.bootstrap(["--shortcut-version", "2", "看這個 https://youtu.be/abc”"], urlopen)
        self.assertEqual(code, 1)
        self.assertIn("下載失敗", out)
        self.assertFalse((self.magpie / "app").exists())
        self.assertEqual(queue.due(self.magpie / "queue.json"), ["https://youtu.be/abc"])
        self.assertIn("第一次使用要有網路", (self.magpie / "notice.txt").read_text(encoding="utf-8"))
        system.assert_not_called()                          # 不在 iPhone 上：不會呼叫 open


class ShortcutVersionTest(OnPhone):
    def grab(self, texts, version=None, flag=False, is_online=online, engines=None):
        engines = engines or {"ytdlp": FakeEngine("ytdlp", files=["a.mp4"])}
        with mock.patch("magpie.cli._open_url") as back, mock.patch("magpie.shortcut.time.sleep") as sleep, \
                mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            code, out = run(cli.cmd_grab, texts, shortcut=flag, shortcut_version=version,
                            is_online=is_online, engines=engines)
        return code, out, back, sleep

    def notice(self):
        return shortcut.notice_file().read_text(encoding="utf-8")

    def test_current_shortcut_gets_notice_and_returns(self):
        code, out, back, sleep = self.grab(["https://youtu.be/x"], version=shortcut.CURRENT_VERSION)
        self.assertEqual(code, 0)
        back.assert_called_once_with("shortcuts://")
        sleep.assert_not_called()
        self.assertIn("✓ 存進照片：1 個檔案", self.notice())
        self.assertNotIn("新版", self.notice())

    def test_old_shortcut_is_reminded_once_a_day(self):
        code, out, back, sleep = self.grab(["https://youtu.be/x"], flag=True)        # 第 1 版只帶 --shortcut
        self.assertIn("捷徑有新版", out)
        self.assertIn(shortcut.UPDATE_PAGE, out)
        sleep.assert_called_once_with(shortcut.REMIND_SECONDS)
        back.assert_called_once_with("shortcuts://")
        self.assertIn("捷徑有新版", self.notice())
        _, out2, _, sleep2 = self.grab(["https://youtu.be/y"], flag=True)
        self.assertIn("捷徑有新版", out2)                     # 還是印出來，但不再停下來等
        sleep2.assert_not_called()

    def test_offline_notice(self):
        code, out, back, _ = self.grab(["https://youtu.be/x"], version=2, is_online=offline)
        self.assertIn("◷ 沒有網路", self.notice())
        back.assert_called_once()

    def test_no_url_from_shortcut_updates_instead(self):
        # 直接按捷徑（沒有分享網址）＝ 收更新；一樣要回到捷徑，不然捷徑會卡在「等待返回」
        with mock.patch("magpie.updater.update_app", return_value=(True, "已更新到 v9.9.9：\n • 新功能")) as up, \
             mock.patch("magpie.updater.upgrade_engines", return_value=True) as eng, \
             mock.patch("magpie.updater.mark_checked") as mark:
            code, out, back, _ = self.grab(["沒有網址的文字"], version=2)
        self.assertEqual(code, 0)
        up.assert_called_once()
        eng.assert_called_once()
        mark.assert_called_once()
        back.assert_called_once_with("shortcuts://")
        self.assertIn("已更新到 v9.9.9", self.notice())
        self.assertIn("下載引擎已更新", self.notice())
        self.assertNotIn("沒有找到網址", self.notice())

    def test_shortcut_icloud_link_counts_as_no_url(self):
        # 剪貼簿裡的捷徑 iCloud 連結不是要下載的東西（以前會存一張捷徑 app 的預覽圖）
        with mock.patch("magpie.updater.update_app", return_value=(False, "已經是最新版 v0.5.0")) as up, \
             mock.patch("magpie.updater.upgrade_engines", return_value=False), \
             mock.patch("magpie.updater.mark_checked"), \
             mock.patch("magpie.core.grab") as grab:
            code, out, back, _ = self.grab(["https://www.icloud.com/shortcuts/a1ecb8bb9f4c44c88cee463e7c0e606c"], version=2)
        grab.assert_not_called()
        up.assert_called_once()
        self.assertIn("已經是最新版", self.notice())
        self.assertIn("下載引擎更新失敗", self.notice())

    def test_no_url_offline_does_not_update(self):
        with mock.patch("magpie.updater.update_app") as up, mock.patch("magpie.updater.upgrade_engines") as eng:
            code, out, back, _ = self.grab([""], version=2, is_online=offline)
        up.assert_not_called()
        eng.assert_not_called()
        back.assert_called_once_with("shortcuts://")
        self.assertIn("沒有網路，沒辦法更新", self.notice())

    def test_no_url_without_shortcut_still_says_no_url(self):
        with mock.patch("magpie.updater.update_app") as up:
            code, out, back, _ = self.grab(["沒有網址的文字"])
        up.assert_not_called()
        self.assertEqual(code, 2)
        self.assertIn("沒有找到網址", out)

    def test_crash_still_returns_to_shortcut(self):
        with mock.patch("magpie.core.grab", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                self.grab(["https://youtu.be/x"], version=2)
        self.assertIn("Magpie 出錯", self.notice())

    def test_stale_notice_is_removed(self):
        shortcut.write_notice("舊的結果")
        with mock.patch("magpie.core.grab", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.grab(["https://youtu.be/x"], version=2)
        self.assertFalse(shortcut.notice_file().exists())

    def test_leftovers_are_moved_aside_not_saved_again(self):
        """上次在選擇清單按了取消、留在 inbox 的檔案：下次開始前移到 downloads/未存進照片，不會被一起存進照片。"""
        from magpie import core, paths
        (paths.inbox() / "old1.jpg").write_bytes(b"x")
        (paths.inbox() / "old2.jpg").write_bytes(b"y")
        code, out, back, _ = self.grab(["https://youtu.be/x"], version=2)
        left = sorted(p.name for p in (paths.downloads() / core.LEFTOVER_DIR).iterdir())
        self.assertEqual(left, ["old1.jpg", "old2.jpg"])
        inbox = [p.name for p in paths.inbox().iterdir()]
        self.assertEqual(len(inbox), 1)                         # 只剩這次下載的
        self.assertNotIn("old1.jpg", inbox)
        self.assertIn("✓ 存進照片：1 個檔案", self.notice())
        self.assertIn("未存進照片", self.notice())
        self.assertIn("2 個", self.notice())

    def test_leftovers_untouched_outside_shortcut(self):
        from magpie import paths
        (paths.inbox() / "old.jpg").write_bytes(b"x")
        self.grab(["https://youtu.be/x"])                      # 電腦或直接打指令：不動 inbox 裡原本的
        self.assertTrue((paths.inbox() / "old.jpg").exists())

    def test_not_from_shortcut_writes_nothing(self):
        code, out, back, _ = self.grab(["https://youtu.be/x"])
        back.assert_not_called()
        self.assertFalse(shortcut.notice_file().exists())

    def test_quiet_output_in_shortcut_mode(self):
        """捷徑模式：a-Shell 畫面不顯示 yt-dlp 的英文提醒和引擎細節，但 logs/shortcut.log 有完整紀錄（每次覆蓋）。"""
        from magpie import paths
        shown = []
        q = cli.ShortcutLog(show=shown.append)
        for line in ("[1/1] YouTube：https://youtu.be/x", "  用 ytdlp 下載…",
                     "  （提醒）[youtube] No supported JavaScript runtime could be found.",
                     "  下載中 30%", "  ✓ 完成：1 個要存進照片", "    · 備註"):
            q(line)
        q.close()
        self.assertEqual(shown, ["[1/1] YouTube：https://youtu.be/x", "  下載中 30%", "  ✓ 完成：1 個要存進照片"])
        text = (paths.logs_dir() / "shortcut.log").read_text(encoding="utf-8")
        self.assertIn("No supported JavaScript runtime", text)
        self.assertIn("用 ytdlp 下載", text)
        q2 = cli.ShortcutLog(show=shown.append)
        q2("第二次")
        q2.close()
        text2 = (paths.logs_dir() / "shortcut.log").read_text(encoding="utf-8")
        self.assertNotIn("JavaScript", text2)                   # 只留最近一次
        self.assertIn("第二次", text2)

    def test_grab_from_shortcut_prints_banner(self):
        code, out, back, _ = self.grab(["https://youtu.be/x"], version=2)
        self.assertIn("Magpie 下載中", out)
        self.assertNotIn("用 ytdlp 下載", out)
        from magpie import paths
        self.assertIn("用 ytdlp 下載", (paths.logs_dir() / "shortcut.log").read_text(encoding="utf-8"))

    def test_main_parses_version(self):
        with mock.patch("magpie.cli.cmd_grab", return_value=0) as grab:
            cli.main(["--shortcut", "--shortcut-version", "2", "https://youtu.be/x"])
        self.assertEqual(grab.call_args[1]["shortcut_version"], 2)

    def test_summarize_failures(self):
        bad = [Result("u1", status="failed", message="找不到影片"), Result("u2", status="need_login", message="要登入")]
        text = shortcut.summarize(bad, 0)
        self.assertIn("✗ 找不到影片", text)
        self.assertIn("另外 1 個也失敗", text)
        self.assertEqual(shortcut.version_of(False, 0), 0)
        self.assertEqual(shortcut.version_of(True, 0), 1)
        self.assertEqual(shortcut.version_of(True, 3), 3)


class InstallScriptTest(unittest.TestCase):
    def test_remember_offline_keeps_queue_format(self):
        tmp = Path(tempfile.mkdtemp(prefix="magpie_test_"))
        try:
            ns = {"__name__": "magpie_install"}
            exec(compile((ROOT / "install.py").read_text(encoding="utf-8"), "install.py", "exec"), ns)
            self.assertEqual(ns["_remember_offline"](tmp, ["https://pin.it/abc。", "https://pin.it/abc"]), 1)
            self.assertEqual(queue.due(tmp / "queue.json"), ["https://pin.it/abc"])
            self.assertTrue(ns["_from_shortcut"](["--shortcut-version", "2"]))
            self.assertFalse(ns["_from_shortcut"]([]))
        finally:
            remove_tree(tmp)

    def test_docs_mention_shortcut_flow(self):
        text = (ROOT / "install.py").read_text(encoding="utf-8")
        self.assertTrue(re.search(r"捷徑.*自動", text))


if __name__ == "__main__":
    unittest.main()
