"""最後才跑（檔名排最後）：測試不能留下暫存資料夾（使用者的規則：測試完要刪掉暫存資料）。"""
import tempfile
import unittest
from pathlib import Path

from tests.helpers import STARTED, TEMP_PREFIXES


class NoLeftoversTest(unittest.TestCase):
    def test_no_temp_folders_left(self):
        left = [p.name for p in Path(tempfile.gettempdir()).iterdir()
                if p.name.startswith(TEMP_PREFIXES) and p.stat().st_mtime >= STARTED - 1]
        self.assertEqual(left, [], "測試留下了暫存資料夾")


if __name__ == "__main__":
    unittest.main()
