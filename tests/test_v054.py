"""v0.5.4：yeep.json、Yeep Hub 卡片的即時數據（magpie/yeepstatus.py）。"""
import json
import os
import re
import tempfile
import unittest
from unittest import mock

from tests.helpers import ROOT, TempHome, remove_tree
from magpie import history, paths, queue, yeepstatus


class Res:
    def __init__(self, url, status="ok", site="instagram"):
        self.url, self.status, self.site, self.files, self.message = url, status, site, [], ""


class YeepJsonTest(unittest.TestCase):
    def test_yeep_json(self):
        data = json.loads((ROOT / "yeep.json").read_text(encoding="utf-8"))
        self.assertEqual((data["yeep"], data["id"]), (1, "magpie"))
        self.assertIn("Magpie.bat", data["launch"])
        for p in data["launch"] + [data["version"]["file"]]:
            self.assertFalse(p.startswith(("/", "\\")) or ".." in p)
            self.assertTrue((ROOT / p).exists(), p)
        src = (ROOT / data["version"]["file"]).read_text(encoding="utf-8")
        m = re.search(data["version"]["regex"], src, re.M)
        import magpie
        self.assertEqual(m.group(1), magpie.__version__)


class StatusTest(TempHome):
    def setUp(self):
        super().setUp()
        self.sdir = tempfile.mkdtemp(prefix="magpie_test_")
        self.addCleanup(remove_tree, self.sdir)

    def _read(self):
        with open(os.path.join(self.sdir, "magpie.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_no_write_without_target(self):
        # 測試（MAGPIE_HOME 換過、沒有 YEEPHUB_STATUS_DIR）和手機都不寫：不會寫到使用者真的 Yeep Hub
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("YEEPHUB_STATUS_DIR", None)
            self.assertIsNone(yeepstatus.status_dir())
            self.assertIsNone(yeepstatus.write())
            os.environ.pop("MAGPIE_HOME")
            with mock.patch.object(paths, "is_ios", return_value=True):
                self.assertIsNone(yeepstatus.status_dir())
            with mock.patch.object(paths, "is_ios", return_value=False):
                self.assertTrue(yeepstatus.status_dir().endswith(os.path.join("Yeep", "status")))
            os.environ["MAGPIE_HOME"] = self._tmp

    def test_queue_and_history_update_card(self):
        with mock.patch.dict(os.environ, {"YEEPHUB_STATUS_DIR": self.sdir}):
            queue.add("https://www.instagram.com/p/a/")
            data = self._read()
            self.assertEqual(data["items"][0], {"label": "離線佇列", "value": "1 個", "tone": "warn"})
            queue.mark("https://www.instagram.com/p/a/", True)
            self.assertEqual(self._read()["items"][0]["value"], "沒有")
            history.add([Res("https://www.instagram.com/p/a/")])
            data = self._read()
            self.assertEqual(data["items"][1]["label"], "最近下載")
            self.assertIn("instagram", data["line"])
            self.assertLessEqual(len(data["line"]), 80)
            self.assertNotIn("instagram.com/p/a", json.dumps(data))      # 不放網址
            self.assertFalse([n for n in os.listdir(self.sdir) if n.endswith(".tmp")])

    def test_write_errors_never_break_download(self):
        with mock.patch.dict(os.environ, {"YEEPHUB_STATUS_DIR": self.sdir}):
            with mock.patch.object(yeepstatus.jsonfile, "write", side_effect=OSError("disk full")):
                self.assertIsNone(yeepstatus.write())
            # queue.save 自己的檔還是要寫得進去
            with mock.patch.object(yeepstatus, "write", side_effect=AssertionError("never raised")) as w:
                w.side_effect = None
                queue.add("https://x.com/a/status/1")
            self.assertEqual(len(queue.load()), 1)


if __name__ == "__main__":
    unittest.main()


class QueueOnOpenTest(TempHome):
    def test_card_says_open_to_retry(self):
        d = yeepstatus.build([{"url": "a"}, {"url": "b"}], [])
        self.assertIn("按「開啟」", d["line"])
        self.assertIn("2 個", d["line"])
        self.assertLessEqual(len(d["line"]), 80)
        self.assertEqual(yeepstatus.build([], [])["line"], "")

    def test_first_check_soon_after_opening(self):
        src = (ROOT / "magpie" / "gui.py").read_text(encoding="utf-8")
        self.assertIn("root.after(AUTO_QUEUE_FIRST_MS, self._auto_queue_tick)", src)
        from magpie import gui
        self.assertLessEqual(gui.AUTO_QUEUE_FIRST_MS, 5000)
