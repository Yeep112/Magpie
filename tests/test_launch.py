"""給別人用之前的 20 件事（v0.7.0）：顏色看得清楚、隱私頁寫的和程式一樣。鍵盤在視窗自我檢查（gui --selftest）。"""
import re
import unittest

from tests.helpers import ROOT

from magpie import gui, legal


def contrast(a, b):
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


class LaunchTest(unittest.TestCase):
    def test_small_text_is_readable(self):
        # 各系統視窗的底色：Windows 淺灰、Mac 淺灰、Linux 的預設主題；紀錄框是白色
        for back in ("#ffffff", "#f0f0f0", "#ececec", "#d9d9d9"):
            self.assertGreaterEqual(contrast(gui.COLORS["sub"], back), 4.5, back)
        for name in ("ok", "err", "info"):
            self.assertGreaterEqual(contrast(gui.COLORS[name], "#ffffff"), 4.5, name)
        src = (ROOT / "magpie" / "gui.py").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'foreground="#', src), [], "顏色寫在 COLORS，才量得到")

    def test_privacy_page_lists_every_site_the_program_contacts(self):
        page = (ROOT / "docs" / "隱私.md").read_text(encoding="utf-8")
        for host in ("github.com", "raw.githubusercontent.com", "api.telegram.org", "pypi.org"):
            self.assertIn(host, page)
        from magpie import cookiehelp, sites
        known = {d for s in sites.SITES for d in s.domains}            # 使用者貼的網站、它們的登入頁
        known |= {h for h in re.findall(r"https?://([a-z0-9.-]+)", " ".join(
            v for v in vars(cookiehelp).values() if isinstance(v, str)))}    # 選單裡要自己點的
        ok = ("github.com", "raw.githubusercontent.com", "api.telegram.org", "deno.com")      # deno：錯誤訊息裡寫的網址，不連
        for f in list((ROOT / "magpie").rglob("*.py")) + [ROOT / "install.py", ROOT / "run.py"]:
            for host in re.findall(r"https?://([A-Za-z0-9.-]+\.[a-z]{2,})", f.read_text(encoding="utf-8")):
                self.assertTrue(host in ok or any(host == d or host.endswith("." + d) for d in known),
                                f"{f.name} 會連到 {host}：docs/隱私.md 寫了嗎？寫了再加到這裡")

    def test_how_to_delete_and_link(self):
        page = (ROOT / "docs" / "隱私.md").read_text(encoding="utf-8")
        for w in ("a-Shell", "文件 › Magpie", "cookies", "全部刪掉"):
            self.assertIn(w, page)
        self.assertIn("docs/隱私.md", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn("刪掉", legal.PRIVACY)


if __name__ == "__main__":
    unittest.main()
