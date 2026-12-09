"""測試共用：每個測試用自己的暫存 Magpie 資料夾，不會碰到真的資料。"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class TempHome(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="magpie_test_")
        self.home = Path(self._tmp)
        self._old = os.environ.get("MAGPIE_HOME")
        os.environ["MAGPIE_HOME"] = self._tmp

    def tearDown(self):
        if self._old is None:
            os.environ.pop("MAGPIE_HOME", None)
        else:
            os.environ["MAGPIE_HOME"] = self._old
        shutil.rmtree(self._tmp, ignore_errors=True)


def installed(module):
    try:
        __import__(module)
        return True
    except ImportError:
        return False
