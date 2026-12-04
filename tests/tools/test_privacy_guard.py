"""tools/privacy_guard.py: blocks private holdings, account data and host-name author e-mails.

All private data here is SYNTHETIC (invented tickers, quantities, values and account names),
written to a temporary folder; the real private folder is never read.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

GUARD_PATH = Path(__file__).resolve().parents[2] / "tools" / "privacy_guard.py"


def load_guard(private_dir: Path):
    spec = importlib.util.spec_from_file_location("privacy_guard_under_test", GUARD_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.PRIV = private_dir
    return mod


class GuardRepoCase(unittest.TestCase):
    """A temporary repository and a synthetic private folder. Holds no tests itself."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.priv = root / "private"
        self.priv.mkdir()
        (self.priv / "holdings_2099-01-01.txt").write_text("ZZQX 123 $45,678.90\nQQZY 7 $1,234.50\n")
        (self.priv / "accounts_2099-01-01.json").write_text(json.dumps({
            "cash": {"Example Brokerage Joint": 23456.78},
            "positions": {"ZZQX": {"qty": 123.0, "value": 45678.9, "by_account": {"Example Brokerage Joint": 45678.9},
                                   "gain_loss_by_account": {"Example Brokerage Joint": -3210.55}}},
        }))
        self.repo = root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@users.noreply.github.com")
        self.guard = load_guard(self.priv)

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True, env=env)

    def stage(self, name: str, text: str):
        p = self.repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        self.git("add", name)

    def reasons(self):
        return self.guard.check(str(self.repo), "staged")


class PrivacyGuardTest(GuardRepoCase):
    def test_clean_change_passes(self):
        self.stage("notes.md", "ZZQX reported revenue of $9.9 billion; the stock trades at $88.12.\n")
        self.assertEqual(self.reasons(), [])

    def test_position_value_blocks(self):
        self.stage("notes.md", "total 45,678.90\n")
        self.assertTrue(any("private dollar value" in r for r in self.reasons()))

    def test_account_cash_and_gain_loss_block(self):
        self.stage("a.md", "cash 23,456.78\n")
        self.assertTrue(any("private dollar value" in r for r in self.reasons()))
        self.git("reset", "-q")
        self.stage("b.md", "loss 3210.55\n")
        self.assertTrue(any("private dollar value" in r for r in self.reasons()))

    def test_account_name_blocks(self):
        self.stage("notes.md", "moved shares into example brokerage joint\n")
        self.assertTrue(any("brokerage account name" in r for r in self.reasons()))

    def test_ticker_with_share_count_and_dollars_blocks(self):
        self.stage("notes.md", "ZZQX 123 shares at $371.37\n")
        self.assertTrue(any("share count" in r for r in self.reasons()))

    def test_private_file_names_block_including_backups(self):
        for name in ("accounts_2099-01-01.json", "tracked.json.bak-2099-01-01", "data/watchlist.json"):
            with self.subTest(name=name):
                self.git("reset", "-q")
                self.stage(name, "{}\n")
                self.assertTrue(any("private file name" in r for r in self.reasons()))

    def test_host_name_author_email_blocks(self):
        self.stage("notes.md", "ok\n")
        self.git("config", "user.email", "someone@laptop.local")
        self.assertTrue(any("host name" in r for r in self.reasons()))

    def test_host_email_detection(self):
        self.assertTrue(self.guard.host_email("someone@Example-Laptop.local"))
        self.assertFalse(self.guard.host_email("123+user@users.noreply.github.com"))
        self.assertFalse(self.guard.host_email(""))

    def test_values_are_not_printed(self):
        self.stage("notes.md", "total 45,678.90 and 23,456.78\n")
        text = "\n".join(self.reasons())
        for secret in ("45,678.90", "23,456.78", "Example Brokerage Joint"):
            self.assertNotIn(secret, text)


class TreeModeTest(GuardRepoCase):
    """--tree scans every file tracked at HEAD (the periodic whole-tree review), not only new changes."""

    def commit(self, name: str, text: str):
        self.stage(name, text)
        self.git("commit", "-q", "-m", "add " + name)

    def tree_reasons(self):
        return self.guard.check(str(self.repo), "tree")

    def test_a_clean_tree_passes(self):
        self.commit("notes.md", "ZZQX reported revenue of $9.9 billion.\n")
        self.commit("docs/more.md", "nothing private\n")
        self.assertEqual(self.tree_reasons(), [])

    def test_private_data_committed_long_ago_is_found(self):
        self.commit("old/notes.md", "total 45,678.90\n")
        self.commit("later.md", "unrelated\n")
        self.assertEqual(self.guard.check(str(self.repo), "staged"), [])
        self.assertTrue(any(r.startswith("old/notes.md:") and "private dollar value" in r for r in self.tree_reasons()))

    def test_a_committed_private_file_name_is_found(self):
        self.commit("data/watchlist.json", "{}\n")
        self.assertTrue(any("private file name" in r for r in self.tree_reasons()))

    def test_it_reads_committed_content_not_the_working_tree(self):
        self.commit("notes.md", "total 45,678.90\n")
        (self.repo / "notes.md").write_text("clean now, but not committed\n")
        self.assertTrue(any("private dollar value" in r for r in self.tree_reasons()))


if __name__ == "__main__":
    unittest.main()
