"""Build disposable histories with real Git, no hosted repositories."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/golden-path/scripts"))
from collect_evidence import collect


class HistoryTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()

    def git(self, *args, day="2026-03-15"):
        env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                   GIT_AUTHOR_DATE=day + "T12:00:00Z", GIT_COMMITTER_DATE=day + "T12:00:00Z")
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=t@example.org",
                                        "-c", "core.hooksPath=" + os.devnull, *args],
                                       cwd=self.root, env=env, text=True)

    def commit(self, day):
        self.git("add", ".")
        self.git("commit", "-qm", "example", day=day)

    def test_non_git(self):
        (self.root / "example").touch()
        (self.root / ".env").touch()
        (self.root / "alias").symlink_to(self.root / "example")
        data = collect(self.root)
        self.assertEqual(data["files"], ["example"])
        self.assertIsNone(data["head"])
        self.assertTrue(data["limits"])

    def test_ignore_untracked_and_unborn(self):
        self.git("init", "-q")
        (self.root / ".gitignore").write_text("private\n")
        for name in ("live", "private", ".env.local", "cert.pem"):
            (self.root / name).touch()
        data = collect(self.root)
        self.assertEqual(data["files"], [".gitignore", "live"])
        self.assertTrue(data["limits"])
        self.assertEqual(data["commits"], [])

    def test_cross_scope_rename(self):
        self.git("init", "-q")
        old = self.root / "old file"
        old.write_text("test data")
        self.commit("2026-03-01")
        folder = self.root / "nested"
        folder.mkdir()
        old.rename(folder / "new file")
        self.commit("2026-03-15")
        (folder / "pending").touch()
        before = self.git("status", "--porcelain")
        data = collect(folder)
        self.assertEqual(data["files"], ["new file", "pending"])
        self.assertEqual(data["commits"][0]["changes"], [{"status":"R100", "paths":["new file"]}])
        self.assertEqual(before, self.git("status", "--porcelain"))
        self.assertEqual(len(collect(self.root)["commits"]), 2)
        self.assertEqual(len(collect(self.root, count=1)["commits"]), 1)
        self.assertEqual(len(collect(self.root, days=7)["commits"]), 1)
        self.assertFalse(collect(self.root, history=False)["commits"])
        self.assertEqual(data, collect(folder))

    def test_shallow_boundary(self):
        self.git("init", "-q")
        (self.root / "code").touch()
        self.commit("2026-03-01")
        (self.root / "code").write_text("second")
        self.commit("2026-03-02")
        self.git("clone", "--quiet", "--depth=1", self.root.as_uri(), "copy")
        data = collect(self.root / "copy")
        self.assertFalse(data["commits"])
        self.assertIn("Shallow", data["limits"][0])

    def test_scoped_history_finds_quiet_area(self):
        self.git("init", "-q")
        quiet = self.root / "quiet"
        quiet.mkdir()
        (quiet / "choice").touch()
        self.commit("2026-03-01")
        (self.root / "elsewhere").touch()
        self.commit("2026-03-02")
        recent = collect(quiet, count=1)["commits"]
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["changes"], [{"status":"A", "paths":["choice"]}])
