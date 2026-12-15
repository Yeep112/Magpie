"""v0.6.0：Yeep Hub 卡片的「開著」（電腦版視窗開著時即時數據帶 running：version、pid）。"""
import json
import os
import tempfile
import unittest
from unittest import mock

from magpie import queue, yeepstatus
from tests.helpers import TempHome, remove_tree


class RunningTest(TempHome):
    def setUp(self):
        super().setUp()
        self.sdir = tempfile.mkdtemp(prefix="magpie_test_")
        self.addCleanup(remove_tree, self.sdir)
        self.addCleanup(setattr, yeepstatus, "RUNNING", None)

    def _read(self):
        with open(os.path.join(self.sdir, "magpie.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_running_written_and_kept_by_cli(self):
        with mock.patch.dict(os.environ, {"YEEPHUB_STATUS_DIR": self.sdir}):
            yeepstatus.write()
            self.assertNotIn("running", self._read())                 # 沒開視窗：不寫
            yeepstatus.mark_running("0.6.0")
            yeepstatus.write()
            self.assertEqual(self._read()["running"], {"version": "0.6.0", "pid": os.getpid()})
            yeepstatus.RUNNING = None                                  # 指令列下載（另一個程式）再寫一次
            queue.add("https://www.instagram.com/p/a/")
            data = self._read()
            self.assertEqual(data["running"]["version"], "0.6.0")      # 視窗那個的 running 留著
            self.assertEqual(data["items"][0]["value"], "1 個")


if __name__ == "__main__":
    unittest.main()
