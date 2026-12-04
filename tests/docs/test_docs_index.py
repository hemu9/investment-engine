"""docs/README.md lists every document in docs/, and every relative link in it resolves (public-maturity plan P2.2)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

DOCS = Path(__file__).resolve().parents[2] / "docs"
INDEX = DOCS / "README.md"
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


class DocsIndexTests(unittest.TestCase):
    def test_every_document_is_listed(self) -> None:
        text = INDEX.read_text(encoding="utf-8")
        linked = {(DOCS / target).resolve() for target in LINK.findall(text)}
        documents = {p.resolve() for p in DOCS.rglob("*.md") if p != INDEX}
        missing = sorted(str(p.relative_to(DOCS)) for p in documents - linked)
        self.assertEqual(missing, [], "add these to docs/README.md")

    def test_every_relative_link_resolves(self) -> None:
        targets = [t for t in LINK.findall(INDEX.read_text(encoding="utf-8")) if not re.match(r"[a-z]+:", t)]
        self.assertGreater(len(targets), 100)
        broken = sorted(t for t in targets if not (DOCS / t).exists())
        self.assertEqual(broken, [])


if __name__ == "__main__":
    unittest.main()
