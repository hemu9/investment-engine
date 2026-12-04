"""Block commits that would publish the owner's holdings, accounts or machine identity.

    python3 -I -B tools/privacy_guard.py --staged [--repo PATH]     # the pre-commit hook: staged additions
    python3 -I -B tools/privacy_guard.py --worktree [--repo PATH]   # check runner: uncommitted and untracked changes
    python3 -I -B tools/privacy_guard.py --tree [--repo PATH]       # periodic review: every file tracked at HEAD

This file holds no private data. At run time it reads the latest files in ~/investment-engine-private/
(or $INVESTMENT_ENGINE_PRIVATE): holdings_*.txt (TICKER SHARES $VALUE rows) and accounts_*.json.
Blocks:
  (1) a position's dollar value, an account's cash balance or a gain/loss (with cents, from $1,000),
      or a held ticker with its share count or value on the same line;
  (2) private file names (holdings_*, accounts_*, watchlist.json, tracked.json, followups.json, ... and their .bak copies);
  (3) a file adding 15+ distinct held tickers together with 15+ dollar amounts (a portfolio dump);
  (4) a brokerage account name taken from accounts_*.json;
  (5) --staged only: a commit author e-mail made from this machine's host name (e.g. user@host.local), which
      git uses when no user.email is set. Use the GitHub noreply address instead.
Tickers alone never block. Exit 1 with the reasons (values are not printed); exit 0 otherwise.
"""

import argparse
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path

PRIV = Path(os.environ.get("INVESTMENT_ENGINE_PRIVATE", Path.home() / "investment-engine-private"))
PRIVATE_NAMES = re.compile(
    r"(^|/)(holdings_[^/]*\.txt|accounts_[^/]*\.json|holdings_report_state\.json|watchlist\.json|weekly_state\.json"
    r"|curiosity\.json|results_dates\.json|prices_[^/]*\.json|tracked\.json|followups\.json|signposts\.json|themes\.json)"
    r"(\.bak[^/]*)?$")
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


def accounts():
    """(extra dollar values with a label, account names) from the latest accounts_*.json, if any."""
    fs = sorted(PRIV.glob("accounts_*.json"))
    if not fs:
        return [], []
    try:
        a = json.loads(fs[-1].read_text())
    except (OSError, ValueError):
        return [], []
    vals = []
    cash = a.get("cash") or {}
    for name, v in cash.items():
        if isinstance(v, (int, float)):
            vals.append((float(v), "account cash"))
    for t, pos in (a.get("positions") or {}).items():
        if isinstance(pos.get("value"), (int, float)):
            vals.append((float(pos["value"]), t))
        for key in ("by_account", "gain_loss_by_account"):
            for v in (pos.get(key) or {}).values():
                for x in (v.values() if isinstance(v, dict) else [v]):
                    if isinstance(x, (int, float)):
                        vals.append((float(x), t))
    return vals, [n for n in cash if len(n) >= 6]


def value_forms(v):
    """'$12,345.60' -> {'12,345.60', '12345.60', '12345.6'} (a made-up example); values under $1,000 are too common to match alone."""
    x = abs(float(str(v).replace("$", "").replace(",", "")))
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


def tree_files(repo):
    """Every file tracked at HEAD, read from the committed blobs (not the working tree): {path: lines}, names."""
    listing = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "-z", "--full-tree", "HEAD"],
                             capture_output=True, check=True).stdout
    entries = []
    for record in listing.split(b"\0"):
        meta, _, path = record.partition(b"\t")
        if meta.split()[1:2] == [b"blob"]:
            entries.append((meta.split()[2], path.decode("utf-8", errors="surrogateescape")))
    batch = subprocess.run(["git", "-C", repo, "cat-file", "--batch"], input=b"".join(sha + b"\n" for sha, _ in entries),
                           capture_output=True, check=True).stdout
    per, pos = {}, 0
    for _, path in entries:
        header_end = batch.index(b"\n", pos)
        size = int(batch[pos:header_end].split()[2])
        body = batch[header_end + 1:header_end + 1 + size]
        pos = header_end + 1 + size + 1
        per[path] = body.decode("utf-8", errors="ignore").splitlines() if size < 20_000_000 else []
    return per, [path for _, path in entries]


def author_email(repo):
    ident = subprocess.run(["git", "-C", repo, "var", "GIT_AUTHOR_IDENT"], capture_output=True, text=True).stdout
    m = re.search(r"<([^>]*)>", ident)
    return m.group(1) if m else ""


def host_email(email):
    """True if the address is git's fallback user@<this machine> rather than a real or noreply address."""
    domain = email.rpartition("@")[2].lower()
    if not domain:
        return False
    hosts = {socket.gethostname().lower(), socket.getfqdn().lower()}
    return domain.endswith(".local") or domain in hosts or domain.split(".")[0] in {h.split(".")[0] for h in hosts if h}


def check(repo, mode):
    H = holdings()
    extra, account_names = accounts()
    reasons = []
    if mode == "staged":
        email = author_email(repo)
        if host_email(email):
            reasons.append("commit author e-mail is this machine's host name; set user.email to your GitHub noreply address")
    per, names = tree_files(repo) if mode == "tree" else added_lines(repo, mode)
    for n in names:
        if PRIVATE_NAMES.search(n) or "investment-engine-private" in n:
            reasons.append(f"{n}: a private file name")
    vals = {}
    for t, sh, v in H:
        for form in value_forms(v):
            vals[form] = t
    for x, label in extra:
        for form in value_forms(x):
            vals.setdefault(form, label)
    acct_re = re.compile("|".join(re.escape(n) for n in account_names), re.I) if account_names else None
    tick = {t for t, _, _ in H}
    for f, lines in per.items():
        text = "\n".join(lines)
        for form, t in vals.items():
            # The substring test is only a fast pre-filter: the regex below needs `form` literally, so results are unchanged.
            if form in text and re.search(r"(?<![\d.,])" + re.escape(form) + r"(?![\d])", text):
                reasons.append(f"{f}: contains a private dollar value ({t})")
                break
        if acct_re and acct_re.search(text):
            reasons.append(f"{f}: contains a brokerage account name")
        for t, sh, v in H:
            if t not in text:  # fast pre-filter, as above: the per-line test below needs the ticker literally
                continue
            shv = sh.replace(",", "")
            for line in lines:
                if re.search(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", line) and (
                        re.search(r"(?<![\d.,])" + re.escape(sh) + r"(?![\d.,])", line) or re.search(r"(?<![\d.,])" + re.escape(shv) + r"(?![\d.,])", line)) and DOLLARS.search(line):
                    reasons.append(f"{f}: a held ticker with its share count and a dollar amount on one line ({t})")
                    break
        found = {t for t in tick if t in text and re.search(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", text)}
        if len(found) >= 15 and len(DOLLARS.findall(text)) >= 15:
            reasons.append(f"{f}: {len(found)} held tickers together with {len(DOLLARS.findall(text))} dollar amounts (looks like a portfolio)")
    return sorted(set(reasons))


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--staged", action="store_true")
    g.add_argument("--worktree", action="store_true")
    g.add_argument("--tree", action="store_true")
    ap.add_argument("--repo", default=".")
    a = ap.parse_args()
    rs = check(a.repo, "staged" if a.staged else "tree" if a.tree else "worktree")
    if rs:
        print("privacy guard: BLOCKED (private data would be published)")
        for r in rs:
            print("  -", r)
        sys.exit(1)
    print("privacy guard: ok")


if __name__ == "__main__":
    main()
