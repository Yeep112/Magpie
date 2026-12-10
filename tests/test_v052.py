"""v0.5.2：去哪裡拿 cookies 的連結（指令、通知、Telegram、電腦版選單）。"""
import io
import time
import unittest
from contextlib import redirect_stdout
from unittest import mock

from tests.helpers import ROOT, TempHome

from magpie import cli, config, cookiehelp, gui, notify, paths, shortcut, sites
from magpie.core import Result


def run(fn, *a, **kw):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = fn(*a, **kw)
    return code, buf.getvalue()


class CookieHelpTest(unittest.TestCase):
    def test_links_are_fixed_https(self):
        for url in [cookiehelp.EXPORT_CHROME, cookiehelp.EXPORT_FIREFOX, cookiehelp.GUIDE,
                    *cookiehelp.LOGIN_PAGES.values()]:
            self.assertTrue(url.startswith("https://"), url)
        self.assertIn("cclelndahbckbenkjhflpdbgdldlbecc", cookiehelp.EXPORT_CHROME)   # Get cookies.txt LOCALLY

    def test_every_login_site_has_page(self):
        for s in sites.SITES:
            if s.login_hint:
                self.assertTrue(cookiehelp.login_page(s.key), s.key)

    def test_guide_anchor_matches_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## 需要登入的網站（cookies）", readme)
        self.assertTrue(cookiehelp.GUIDE.endswith("#需要登入的網站cookies"))

    def test_steps_for_site(self):
        text = "\n".join(cookiehelp.steps("instagram", "Instagram"))
        self.assertIn(cookiehelp.EXPORT_CHROME, text)
        self.assertIn("https://www.instagram.com/", text)
        self.assertIn(cookiehelp.GUIDE, text)


class CookiesCommandTest(TempHome):
    def test_all_sites(self):
        code, out = run(cli.cmd_cookies, [])
        self.assertEqual(code, 0)
        self.assertIn(cookiehelp.EXPORT_CHROME, out)
        self.assertIn("https://weverse.io/", out)
        self.assertIn("https://www.threads.com/", out)

    def test_one_site_by_name_or_url(self):
        _, out = run(cli.cmd_cookies, ["weverse"])
        self.assertIn("登入 Weverse（https://weverse.io/）", out)
        self.assertNotIn("各網站的登入頁", out)
        _, out = run(cli.cmd_cookies, ["https://www.instagram.com/p/abc/"])
        self.assertIn("https://www.instagram.com/", out)

    def test_main_dispatch(self):
        code, out = run(cli.main, ["cookies", "instagram"])
        self.assertEqual(code, 0)
        self.assertIn(cookiehelp.EXPORT_CHROME, out)

    def test_doctor_shows_link_when_no_cookies(self):
        with mock.patch("magpie.engines.load_engines", return_value={}):
            _, out = run(cli.cmd_doctor, check_network=False)
        self.assertIn(cookiehelp.GUIDE, out)

    def test_doctor_quiet_when_cookies_fine(self):
        p = paths.cookies_dir() / "instagram.txt"
        p.write_text(f".instagram.com\tTRUE\t/\tTRUE\t{int(time.time()) + 90 * 86400}\tsessionid\tS\n",
                     encoding="utf-8")
        with mock.patch("magpie.engines.load_engines", return_value={}):
            _, out = run(cli.cmd_doctor, check_network=False)
        self.assertNotIn(cookiehelp.GUIDE, out)
        self.assertNotIn("\tS", out)                                     # 不印 cookies 內容


class NoticeTest(TempHome):
    def test_need_login_adds_guide(self):
        r = Result(url="https://www.instagram.com/p/x", site="instagram", status="need_login", message="需要登入")
        self.assertIn(cookiehelp.GUIDE, shortcut.summarize([r], 0))

    def test_preview_adds_guide(self):
        r = Result(url="u", site="threads", status="ok", message="ok")
        r.preview = True
        self.assertIn(cookiehelp.GUIDE, shortcut.summarize([r], 1))

    def test_expired_warning_adds_guide(self):
        r = Result(url="u", site="instagram", status="ok", message="ok")
        r.notes = ["⚠ Instagram 的 cookies 已經過期：請在電腦重新匯出，放進 Magpie/cookies"]
        self.assertIn(cookiehelp.GUIDE, shortcut.summarize([r], 1))

    def test_normal_success_has_no_guide(self):
        r = Result(url="u", site="youtube", status="ok", message="ok")
        self.assertNotIn(cookiehelp.GUIDE, shortcut.summarize([r], 1))


class TelegramTest(TempHome):
    def test_reminder_has_links(self):
        p = paths.cookies_dir() / "instagram.txt"
        p.write_text(f".instagram.com\tTRUE\t/\tTRUE\t{int(time.time()) + 2 * 86400}\tsessionid\tSECRET\n",
                     encoding="utf-8")
        cfg = config.set_values(config.load(), ["telegram_token=T", "telegram_chat_id=1"])
        sent = []
        lines = notify.remind_cookies(cfg, sender=lambda c, t: sent.append(t) or True)
        self.assertEqual(len(lines), 1)
        self.assertIn(cookiehelp.EXPORT_CHROME, sent[0])
        self.assertIn(cookiehelp.GUIDE, sent[0])
        self.assertNotIn("SECRET", sent[0])


class GuiMenuTest(TempHome):
    def test_menu_opens_fixed_links(self):
        opened, folders = [], []
        items = gui.cookie_menu_items(opener=opened.append, folder_opener=folders.append)
        for label, action in items:
            if action:
                action()
        self.assertEqual(folders, [paths.cookies_dir()])
        for url in (cookiehelp.EXPORT_CHROME, cookiehelp.EXPORT_FIREFOX, cookiehelp.GUIDE,
                    "https://www.instagram.com/", "https://weverse.io/"):
            self.assertIn(url, opened)
        labels = [l for l, _ in items if l]
        self.assertTrue(any("Instagram" in l for l in labels))


if __name__ == "__main__":
    unittest.main()
