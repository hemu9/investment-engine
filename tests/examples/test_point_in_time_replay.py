"""examples/point_in_time_replay.py runs offline and prints exactly the committed examples/point_in_time_replay.out.

The example is the project's first-use demo (README "Try it"). This keeps it working and keeps its output, which
the README quotes, true. If a deliberate change alters the output, regenerate the file:

    PYTHONPATH=src python3 examples/point_in_time_replay.py > examples/point_in_time_replay.out
"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "point_in_time_replay.py"
EXPECTED = ROOT / "examples" / "point_in_time_replay.out"


class PointInTimeReplayExampleTests(unittest.TestCase):
    def test_the_example_prints_exactly_the_committed_output(self) -> None:
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(p for p in (str(ROOT / "src"), env.get("PYTHONPATH")) if p)
        run = subprocess.run([sys.executable, str(EXAMPLE)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        self.assertEqual(run.stdout, EXPECTED.read_text(encoding="utf-8"))

    def test_the_example_says_its_data_is_synthetic(self) -> None:
        self.assertTrue(EXPECTED.read_text(encoding="utf-8").startswith("SYNTHETIC DATA:"))

    def test_the_readme_excerpt_appears_in_order_in_the_committed_output(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        marker = readme.index("<!-- example-output:")
        start = readme.index("```text\n", marker) + len("```text\n")
        excerpt = [line for line in readme[start:readme.index("\n```", start)].splitlines() if line != "..."]
        self.assertGreater(len(excerpt), 5)
        output = iter(EXPECTED.read_text(encoding="utf-8").splitlines())
        for line in excerpt:
            with self.subTest(line=line):
                self.assertIn(line, output)  # consumes `output` up to the match, so order is enforced


if __name__ == "__main__":
    unittest.main()
