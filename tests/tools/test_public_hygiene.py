"""tools/public_hygiene.py: the CI check that a pull request publishes no personal or machine identity.

Every identity, path and address below is invented. The git repositories are
temporary and hermetic: no global or system git configuration is read.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

CHECK_PATH = Path(__file__).resolve().parents[2] / "tools" / "public_hygiene.py"
NOREPLY = "123+dev@users.noreply.github.com"


def load_check():
    spec = importlib.util.spec_from_file_location("public_hygiene_under_test", CHECK_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PublicHygieneTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_check()
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=self._tmp.name, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q", "-b", "main")
        self.base = self.commit("README.md", "base\n", "base commit")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args, email=NOREPLY):
        env = dict(self.env, GIT_AUTHOR_NAME="Dev", GIT_AUTHOR_EMAIL=email,
                   GIT_COMMITTER_NAME="Dev", GIT_COMMITTER_EMAIL=email)
        return subprocess.run(["git", "-C", str(self.repo), *args], env=env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, name, content, message, email=NOREPLY):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        self.git("add", name, email=email)
        self.git("commit", "-q", "-m", message, email=email)
        return self.git("rev-parse", "HEAD")

    def findings(self):
        return self.mod.check(self.repo, self.base, self.git("rev-parse", "HEAD"))

    def test_clean_changes_pass(self):
        self.commit("docs/a.md", "Run it from /Users/you/project or /home/runner/work.\n"
                    "Contact: someone@example.com; co-author noreply@anthropic.com\n", "docs: add a\n\nCo-Authored-By: Bot <noreply@anthropic.com>")
        self.assertEqual(self.findings(), [])

    def test_host_name_author_email_is_found(self):
        self.commit("a.txt", "x\n", "change", email="dev@build-box.local")
        found = self.findings()
        self.assertIn("author e-mail is not a GitHub noreply address", found[0])
        self.assertIn("committer e-mail is not a GitHub noreply address", found[1])

    def test_home_directory_path_in_an_added_line_is_found_with_its_line_number(self):
        self.commit("notes.md", "one\nsee /Users/jdoe/projects/x\n", "notes")
        self.assertEqual(self.findings(), ["notes.md:2: home-directory path"])

    def test_windows_and_linux_home_paths_are_found(self):
        self.commit("a.txt", "C:\\Users\\jdoe\\Desktop\n/home/jdoe/repo/\n", "paths")
        self.assertEqual(self.findings(), ["a.txt:1: home-directory path", "a.txt:2: home-directory path"])

    def test_email_outside_the_allowlist_is_found_without_printing_it(self):
        self.commit("a.txt", "write to jane@mail.zz\n", "contact")
        found = self.findings()
        self.assertEqual(found, ["a.txt:1: e-mail address outside the allowlist"])
        self.assertNotIn("jane@mail.zz", " ".join(found))

    def test_commit_message_is_checked(self):
        self.commit("a.txt", "x\n", "fix path /Users/jdoe/repo/")
        self.assertTrue(any("message contains a home-directory path" in f for f in self.findings()))

    def test_private_file_name_is_found(self):
        self.commit("holdings_2099-01-01.txt", "nothing here\n", "add file")
        self.assertIn("holdings_2099-01-01.txt: private file name", self.findings())

    def test_exempt_test_inputs_are_not_content_checked(self):
        self.commit("tests/tools/test_privacy_guard.py", "EMAIL = 'dev@build-box.local'\n", "test input")
        self.assertEqual(self.findings(), [])

    def test_deleted_lines_are_not_findings(self):
        self.commit("a.txt", "C:\\Users\\jdoe\\x\n", "add")
        self.base = self.git("rev-parse", "HEAD")
        self.commit("a.txt", "clean\n", "remove the path")
        self.assertEqual(self.findings(), [])

    def test_main_exits_nonzero_on_findings(self):
        self.commit("a.txt", "jane@mail.zz\n", "contact")
        head = self.git("rev-parse", "HEAD")
        with open(os.devnull, "w") as sink:
            import contextlib
            with contextlib.redirect_stdout(sink):
                code = self.mod.main(["--base", self.base, "--head", head, "--repo", str(self.repo)])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
