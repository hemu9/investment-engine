"""The version is written in two places; they must agree, and CHANGELOG.md must have an entry for it."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import investment_engine

ROOT = Path(__file__).resolve().parents[2]


class VersionTests(unittest.TestCase):
    def test_pyproject_and_package_versions_match(self) -> None:
        # Parsed with a regular expression because tomllib needs Python 3.11 and 3.10 is supported.
        match = re.search(r'^version = "([^"]+)"$', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), investment_engine.__version__)

    def test_the_changelog_has_an_entry_for_this_version(self) -> None:
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(changelog, rf"(?m)^## \[{re.escape(investment_engine.__version__)}\] ")


if __name__ == "__main__":
    unittest.main()
