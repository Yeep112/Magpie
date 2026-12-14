"""推 pending 之前的檢查（tools/prepush.py，從 yeep-core 複製的 tools/prepush_core.py）：用暫存的 git repo 模擬 GitHub。"""
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT, remove_tree

GIT = shutil.which("git")


def load():
    spec = importlib.util.spec_from_file_location("magpie_prepush", os.path.join(str(ROOT), "tools", "prepush.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.P


def g(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=main", *args], cwd=cwd,
                   check=True, capture_output=True)


@unittest.skipUnless(GIT, "沒有 git")
class PrepushTest(unittest.TestCase):
    def test_released_version_is_not_pushed_again(self):
        P = load()
        tmp = Path(tempfile.mkdtemp(prefix="magpie_prepush_"))
        try:
            origin, work = tmp / "origin.git", tmp / "work"
            g(tmp, "init", "--bare", "-q", str(origin))
            g(tmp, "init", "-q", str(work))
            (work / "release.json").write_text(json.dumps({"version": "0.5.4"}), encoding="utf-8")
            g(work, "add", "-A")
            g(work, "commit", "-q", "-m", "v0.5.4")
            g(work, "remote", "add", "origin", str(origin))
            g(work, "push", "-q", "origin", "HEAD:main")
            g(work, "fetch", "-q", "origin")
            (work / "fix.txt").write_text("x", encoding="utf-8")
            g(work, "add", "-A")
            g(work, "commit", "-q", "-m", "fix")
            problems = P.check(str(work), log=lambda *_: None)
            self.assertTrue(any("main 已經是 v0.5.4" in x for x in problems), problems)
            (work / "release.json").write_text(json.dumps({"version": "0.5.5"}), encoding="utf-8")
            g(work, "commit", "-q", "-am", "v0.5.5")
            self.assertEqual(P.check(str(work), log=lambda *_: None), [])
        finally:
            remove_tree(tmp)
