"""v0.4.4：電腦版只開一個視窗、cookies 快過期提醒、Instagram 只抓到 1 個時提醒 cookies。"""
import json
import socket
import time
import unittest

from tests.helpers import TempHome

from magpie import single


def wait_for(cond, timeout=3.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


class SingleWindowTest(TempHome):
    def test_second_launch_is_handed_to_first(self):
        got = []
        server = single.Server(got.append)
        try:
            self.assertTrue(single.lock_file().exists())
            self.assertTrue(single.send("grab-clipboard"))
            self.assertTrue(wait_for(lambda: got == ["grab-clipboard"]))
            self.assertTrue(single.send(single.command_from_flags([])))
            self.assertTrue(wait_for(lambda: got[-1:] == ["show"]))
        finally:
            server.close()
        self.assertFalse(single.lock_file().exists())               # 關掉後不留 lock
        self.assertFalse(single.send("show"))                       # 沒有開著的視窗

    def test_rejects_wrong_token_and_unknown_command(self):
        got = []
        server = single.Server(got.append)
        try:
            for msg in ({"token": "wrong", "cmd": "show"}, {"token": server.token, "cmd": "rm -rf /"}):
                with socket.create_connection(("127.0.0.1", server.port), timeout=2) as s:
                    s.sendall((json.dumps(msg) + "\n").encode("utf-8"))
                    s.settimeout(1)
                    try:
                        reply = s.recv(16)
                    except OSError:
                        reply = b""
                    self.assertNotEqual(reply.strip(), b"ok")
            self.assertFalse(single.send("not-a-command"))
            time.sleep(0.2)
            self.assertEqual(got, [])
        finally:
            server.close()

    def test_stale_lock_means_no_window(self):
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()                                                 # 沒有人在聽這個埠
        single.lock_file().write_text(json.dumps({"port": port, "token": "x"}), encoding="utf-8")
        self.assertFalse(single.send("show", timeout=0.5))

    def test_flags(self):
        self.assertEqual(single.command_from_flags(["--run-queue"]), "run-queue")
        self.assertEqual(single.command_from_flags(["--history"]), "history")
        self.assertEqual(single.command_from_flags([]), "show")


DAY = 86400


def cookie_file(home, name, rows):
    p = home / name
    text = "# Netscape HTTP Cookie File\n" + "".join(
        f"{'#HttpOnly_' if http else ''}.instagram.com\tTRUE\t/\tTRUE\t{int(exp)}\t{n}\tVALUE\n" for n, exp, http in rows)
    p.write_text(text, encoding="utf-8")
    return p


class CookieExpiryTest(TempHome):
    def setUp(self):
        super().setUp()
        from magpie import sites
        self.ig = sites.detect("https://www.instagram.com/p/x/")
        self.now = 2_000_000_000

    def test_states(self):
        from magpie.engines import cookie_status, cookie_warning
        ok = cookie_file(self.home, "a.txt", [("sessionid", self.now + 60 * DAY, True), ("csrftoken", self.now + DAY, False)])
        self.assertEqual(cookie_status(ok, "instagram", self.now)[0], "ok")       # 只看 sessionid，不看別的
        self.assertEqual(cookie_warning(ok, self.ig, self.now), "")
        soon = cookie_file(self.home, "b.txt", [("sessionid", self.now + 3 * DAY, False)])
        self.assertEqual(cookie_status(soon, "instagram", self.now)[0], "soon")
        self.assertIn("再 3 天過期", cookie_warning(soon, self.ig, self.now))
        old = cookie_file(self.home, "c.txt", [("sessionid", self.now - DAY, False)])
        self.assertIn("已經過期", cookie_warning(old, self.ig, self.now))
        none = cookie_file(self.home, "d.txt", [("csrftoken", self.now + 60 * DAY, False)])
        self.assertIn("沒有登入資訊", cookie_warning(none, self.ig, self.now))
        session = cookie_file(self.home, "e.txt", [("sessionid", 0, False)])
        self.assertEqual(cookie_status(session, "instagram", self.now)[0], "unknown")

    def test_grab_warns_in_notice(self):
        import time
        from unittest import mock
        from tests.test_core_cli import FakeEngine
        from magpie import cli, paths, shortcut
        cookie_file(paths.cookies_dir(), "instagram.txt", [("sessionid", time.time() + 2 * DAY, True)])
        engines = {"gallerydl": FakeEngine("gallerydl", files=["1.jpg", "2.jpg"])}
        with mock.patch("magpie.paths.is_ios", return_value=True), mock.patch("magpie.cli._open_url"), \
                mock.patch("magpie.updater.maybe_auto_update", return_value=None), \
                mock.patch("sys.stdout"):
            cli.cmd_grab(["https://www.instagram.com/p/abc/"], shortcut_version=2,
                         is_online=lambda: True, engines=engines)
        notice = shortcut.notice_file().read_text(encoding="utf-8")
        self.assertIn("存進照片：2 個檔案", notice)
        self.assertIn("天過期", notice)

    def test_need_login_with_cookies_says_expired(self):
        import time
        from tests.test_core_cli import FakeEngine
        from magpie import config, core, paths
        from magpie.engines import NeedLogin
        cookie_file(paths.cookies_dir(), "instagram.txt", [("sessionid", time.time() + 60 * DAY, True)])
        res = core.grab("https://www.instagram.com/p/abc/", config.load(),
                        engines={"gallerydl": FakeEngine("gallerydl", error=NeedLogin("401"))},
                        is_online=lambda: True, log=lambda *_: None)
        self.assertEqual(res.status, "need_login")
        self.assertIn("失效", res.message)

    def test_instagram_single_file_without_cookies_hints(self):
        from unittest import mock
        from tests.test_core_cli import FakeEngine
        from magpie import config, core
        with mock.patch("magpie.paths.is_ios", return_value=True):
            res = core.grab("https://www.instagram.com/p/abc/", config.load(),
                            engines={"gallerydl": FakeEngine("gallerydl", files=["1.jpg"])},
                            is_online=lambda: True, log=lambda *_: None)
        self.assertTrue(any("不只 1 張" in n for n in res.notes))


if __name__ == "__main__":
    unittest.main()
