"""tools/install_hooks.sh installs the privacy-guard pre-commit hook into a clone's shared hooks folder.

Every case runs in a temporary repository; the real clone's hooks are never touched.
"""

from __future__ import annotations

import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "install_hooks.sh"
GUARD_LINE = 'tools/privacy_guard.py" --staged'


def _env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


class InstallHooksTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name) / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.hook = self.repo / ".git" / "hooks" / "pre-commit"

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.repo, check=True, capture_output=True, text=True, env=_env())

    def install(self, cwd=None):
        return subprocess.run(["sh", str(SCRIPT)], cwd=cwd or self.repo, capture_output=True, text=True, env=_env())

    def test_installs_an_executable_hook_that_runs_the_guard(self):
        run = self.install()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(GUARD_LINE, self.hook.read_text())
        self.assertTrue(self.hook.stat().st_mode & stat.S_IXUSR)

    def test_running_it_again_changes_nothing(self):
        self.install()
        before = self.hook.read_bytes()
        run = self.install()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("already installed", run.stdout)
        self.assertEqual(self.hook.read_bytes(), before)

    def test_a_different_existing_hook_is_left_unchanged(self):
        self.hook.parent.mkdir(parents=True, exist_ok=True)
        self.hook.write_text("#!/bin/sh\necho someone else's hook\n")
        run = self.install()
        self.assertEqual(run.returncode, 1)
        self.assertIn("not changed", run.stderr)
        self.assertEqual(self.hook.read_text(), "#!/bin/sh\necho someone else's hook\n")
        self.assertEqual([p.name for p in self.hook.parent.iterdir() if p.name.startswith(".pre-commit")], [])

    def test_from_a_linked_worktree_it_installs_into_the_shared_hooks_folder(self):
        self.git("-c", "user.name=T", "-c", "user.email=t@users.noreply.github.com", "commit", "-q", "--allow-empty", "-m", "init")
        linked = Path(self._tmp.name) / "linked"
        self.git("worktree", "add", "-q", str(linked))
        run = self.install(cwd=linked)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(GUARD_LINE, self.hook.read_text())

    def test_it_refuses_when_core_hooks_path_is_set(self):
        self.git("config", "core.hooksPath", "elsewhere")
        run = self.install()
        self.assertEqual(run.returncode, 1)
        self.assertFalse(self.hook.exists())


if __name__ == "__main__":
    unittest.main()
