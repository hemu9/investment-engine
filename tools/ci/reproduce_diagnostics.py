"""CI only: re-run the diagnostics whose committed outputs are publicly reproducible, and compare bytes.

Most diagnostics need git-ignored data, the network or a paid API, and are
not listed here. These five run offline on synthetic fixtures; the commands
are the ones recorded in diagnostics/comparison_feasibility_pilot/REPORT.md.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "diagnostics" / "comparison_feasibility_pilot"
PAIRS = (
    ("workflow.py", "output.txt"),
    ("workflow_r2.py", "output_r2.txt"),
    ("workflow_r3.py", "output_r3.txt"),
    ("revision2_evidence.py", "revision2_evidence.txt"),
    ("revision3_evidence.py", "revision3_evidence.txt"),
)

failures = 0
for script, expected in PAIRS:
    run = subprocess.run([sys.executable, "-I", str(PILOT / script)], cwd=ROOT, capture_output=True)
    same = run.returncode == 0 and run.stdout == (PILOT / expected).read_bytes()
    failures += not same
    print(f"{'IDENTICAL' if same else 'DIFFERS  '}  {script} (exit {run.returncode}) vs {expected}")
    if run.returncode != 0:
        print(run.stderr.decode(errors="replace")[-2000:])
sys.exit(1 if failures else 0)
