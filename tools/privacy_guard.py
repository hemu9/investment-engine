"""EFF-1 part 3: block commits that would publish the owner's holdings (EFF1_PLAN.md §3).

    python3 -I -B tools/privacy_guard.py --staged [--repo PATH]     # the pre-commit hook: staged additions
    python3 -I -B tools/privacy_guard.py --worktree [--repo PATH]   # check runner: uncommitted and untracked changes

This file holds no holdings: it reads the latest ~/investment-engine-private/holdings_*.txt at run time. Blocks:
  (1) a position's dollar value (with cents, from $1,000), or a ticker with its share count or value on the same line;
  (2) private file names (holdings_*, watchlist.json, weekly_state.json, curiosity.json, results_dates.json, prices_*.json);
  (3) a file adding 15+ distinct held tickers together with 15+ dollar amounts (a portfolio dump).
Tickers alone never block. Exit 1 with the reasons (values are not printed); exit 0 otherwise.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

PRIV = Path.home() / "investment-engine-private"
PRIVATE_NAMES = re.compile(r"(^|/)(holdings_[^/]*\.txt|watchlist\.json|weekly_state\.json|curiosity\.json|results_dates\.json|prices_[^/]*\.json)$")
DOLLARS = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?")


def holdings():
    fs = sorted(PRIV.glob("holdings_*.txt"))
    rows = []
    if fs:
        for line in fs[-1].read_text().splitlines():
            p = line.split()
            if len(p) == 3:
                rows.append((p[0], p[1], p[2]))
    return rows


def value_forms(v):
    """'$12,345.60' -> {'12,345.60', '12345.60', '12345.6'} (a made-up example); values under $1,000 are too common to match alone."""
    x = float(v.replace("$", "").replace(",", ""))
    return {f"{x:,.2f}", f"{x:.2f}", repr(x)} if x >= 1000 else set()


def added_lines(repo, mode):
    if mode == "staged":
        diff = subprocess.run(["git", "-C", repo, "diff", "--cached", "-U0", "--no-color", "--no-ext-diff"], capture_output=True, text=True).stdout
        names = subprocess.run(["git", "-C", repo, "diff", "--cached", "--name-only"], capture_output=True, text=True).stdout.split()
        untracked = []
    else:
        diff = subprocess.run(["git", "-C", repo, "diff", "HEAD", "-U0", "--no-color", "--no-ext-diff"], capture_output=True, text=True).stdout
        names = subprocess.run(["git", "-C", repo, "diff", "HEAD", "--name-only"], capture_output=True, text=True).stdout.split()
        untracked = subprocess.run(["git", "-C", repo, "ls-files", "--others", "--exclude-standard"], capture_output=True, text=True).stdout.split()
        untracked = [u for u in untracked if not u.startswith(".claude/")]
    per = {}
    cur = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("+") and not line.startswith("+++") and cur:
            per.setdefault(cur, []).append(line[1:])
    for u in untracked:
        p = Path(repo) / u
        try:
            per[u] = p.read_text(errors="ignore").splitlines() if p.stat().st_size < 20_000_000 else []
        except OSError:
            pass
    return per, names + untracked


def check(repo, mode):
    H = holdings()
    reasons = []
    per, names = added_lines(repo, mode)
    for n in names:
        if PRIVATE_NAMES.search(n) or "investment-engine-private" in n:
            reasons.append(f"{n}: a private file name")
    if not H:
        return reasons
    tick = {t for t, _, _ in H}
    vals = {}
    for t, sh, v in H:
        for form in value_forms(v):
            vals[form] = t
    for f, lines in per.items():
        text = "\n".join(lines)
        for form, t in vals.items():
            if re.search(r"(?<![\d.,])" + re.escape(form) + r"(?![\d])", text):
                reasons.append(f"{f}: contains the dollar value of a held position ({t})")
                break
        for t, sh, v in H:
            shv = sh.replace(",", "")
            for line in lines:
                if re.search(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", line) and (
                        re.search(r"(?<![\d.,])" + re.escape(sh) + r"(?![\d.,])", line) or re.search(r"(?<![\d.,])" + re.escape(shv) + r"(?![\d.,])", line)) and DOLLARS.search(line):
                    reasons.append(f"{f}: a held ticker with its share count and a dollar amount on one line ({t})")
                    break
        found = {t for t in tick if re.search(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", text)}
        if len(found) >= 15 and len(DOLLARS.findall(text)) >= 15:
            reasons.append(f"{f}: {len(found)} held tickers together with {len(DOLLARS.findall(text))} dollar amounts (looks like a portfolio)")
    return sorted(set(reasons))


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--staged", action="store_true")
    g.add_argument("--worktree", action="store_true")
    ap.add_argument("--repo", default=".")
    a = ap.parse_args()
    rs = check(a.repo, "staged" if a.staged else "worktree")
    if rs:
        print("privacy guard: BLOCKED (holdings data would be published)")
        for r in rs:
            print("  -", r)
        sys.exit(1)
    print("privacy guard: ok")


if __name__ == "__main__":
    main()
