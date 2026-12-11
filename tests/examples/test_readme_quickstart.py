"""The README's "Use it in your own code" snippet runs offline and prints exactly the output the README shows.

The snippet is the first code a new user copies, so it must keep working against the real package API, and the
output printed beneath it must stay true. The test also checks that every relative link in the README, and in the
plain-language guide and glossary, points to a file that exists.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def _block_after(text: str, start: int, fence: str) -> tuple[str, int]:
    begin = text.index(fence, start) + len(fence)
    end = text.index("\n```", begin)
    return text[begin:end + 1], end


class ReadmeQuickstartTests(unittest.TestCase):
    def setUp(self) -> None:
        text = README.read_text(encoding="utf-8")
        marker = text.index("<!-- quickstart:")
        self.code, end = _block_after(text, marker, "```python\n")
        self.expected, _ = _block_after(text, end + len("\n```"), "```text\n")

    def test_the_snippet_prints_exactly_the_output_shown(self) -> None:
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(p for p in (str(ROOT / "src"), env.get("PYTHONPATH")) if p)
        run = subprocess.run([sys.executable, "-c", self.code], cwd=ROOT, env=env, capture_output=True, text=True,
                             timeout=120)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        self.assertEqual(run.stdout, self.expected)

    def test_the_snippet_uses_only_the_public_package_api(self) -> None:
        imports = re.findall(r"^from (\S+) import", self.code, flags=re.MULTILINE)
        self.assertIn("investment_engine.point_in_time", imports)
        self.assertTrue(all(m in ("datetime", "investment_engine.point_in_time") for m in imports), imports)


class BeginnerDocumentLinkTests(unittest.TestCase):
    def test_every_relative_link_resolves(self) -> None:
        for document in (README, ROOT / "docs" / "GUIDE.md", ROOT / "docs" / "GLOSSARY.md"):
            targets = [t for t in LINK.findall(document.read_text(encoding="utf-8")) if not re.match(r"[a-z]+:", t)]
            with self.subTest(document=document.name):
                self.assertGreater(len(targets), 5)
                broken = sorted(t for t in targets if not (document.parent / t).exists())
                self.assertEqual(broken, [])

    def test_every_in_page_anchor_to_the_guide_and_glossary_exists(self) -> None:
        anchors = {}
        for name in ("GUIDE.md", "GLOSSARY.md"):
            headings = re.findall(r"^#+ (.+)$", (ROOT / "docs" / name).read_text(encoding="utf-8"), flags=re.MULTILINE)
            anchors[name] = {re.sub(r"[^\w\- ]", "", h).strip().lower().replace(" ", "-") for h in headings}
        for document in (README, ROOT / "docs" / "GUIDE.md", ROOT / "docs" / "GLOSSARY.md"):
            text = document.read_text(encoding="utf-8")
            for name, anchor in re.findall(r"\]\((?:docs/|\./)?(GUIDE\.md|GLOSSARY\.md)?#([^)]+)\)", text):
                target = name or document.name
                if target not in anchors:
                    continue
                with self.subTest(document=document.name, link=f"{target}#{anchor}"):
                    self.assertIn(anchor, anchors[target])


if __name__ == "__main__":
    unittest.main()
