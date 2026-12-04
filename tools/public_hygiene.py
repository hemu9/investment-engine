"""Server-side check that a pull request publishes no personal or machine identity.

    python tools/public_hygiene.py --base BASE_SHA --head HEAD_SHA [--repo PATH]

Runs in CI on every pull request. It needs no private data. tools/privacy_guard.py,
the local pre-commit hook, is the check that knows the owner's holdings; this one
catches what can be recognised without them. It fails if, in the commits from BASE
to HEAD:

  (1) an author or committer e-mail is not a GitHub noreply address;
  (2) a commit message contains a home-directory path or an e-mail address outside
      the allowlist;
  (3) an added line contains a home-directory path (/Users/NAME/, /home/NAME/,
      C:\\Users\\NAME\\) or an e-mail address outside the allowlist;
  (4) an added or renamed file has a private file name (privacy_guard.PRIVATE_NAMES).

Findings name the commit, or the file and line, but never the matched value, so
the log does not republish it. Files that hold such strings on purpose, as test
inputs, are exempt from (3) only (CONTENT_EXEMPT). Exit 1 on any finding.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net", "users.noreply.github.com"}
ALLOWED_EMAIL_SUFFIXES = (".example", ".invalid", ".test")  # reserved names (RFC 2606, RFC 6761)
ALLOWED_EMAILS = {"noreply@github.com", "support@github.com", "git@github.com", "noreply@anthropic.com"}

PLACEHOLDER_USERS = {"you", "user", "username", "USER", "name", "me", "example", "runner", "Shared"}
HOME_PATHS = (
    re.compile(r"(?<![\w.])/Users/([^/\s'\"`<>$]+)/"),
    re.compile(r"(?<![\w.])/home/([^/\s'\"`<>$]+)/"),
    re.compile(r"\b[A-Za-z]:\\\\?Users\\\\?([^\\\s'\"`<>$%]+)\\"),
)

CONTENT_EXEMPT = {
    "tools/privacy_guard.py",
    "tools/public_hygiene.py",
    "tests/tools/test_privacy_guard.py",
    "tests/tools/test_public_hygiene.py",
}


def _private_names() -> re.Pattern:
    spec = importlib.util.spec_from_file_location("privacy_guard_names", ROOT / "tools" / "privacy_guard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.PRIVATE_NAMES


def email_allowed(address: str) -> bool:
    address = address.lower()
    domain = address.rsplit("@", 1)[1]
    return (address in ALLOWED_EMAILS or domain in ALLOWED_EMAIL_DOMAINS
            or domain.endswith(ALLOWED_EMAIL_SUFFIXES) or domain.endswith(".users.noreply.github.com"))


def identity_allowed(address: str) -> bool:
    address = address.lower()
    return address.endswith("@users.noreply.github.com") or address == "noreply@github.com"


def text_problems(text: str) -> list[str]:
    problems = []
    if any(m and m.group(1) not in PLACEHOLDER_USERS for p in HOME_PATHS for m in p.finditer(text)):
        problems.append("home-directory path")
    if any(not email_allowed(m.group(0)) for m in EMAIL.finditer(text)):
        problems.append("e-mail address outside the allowlist")
    return problems


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def added_lines(repo: Path, base: str, head: str):
    """Yield (path, line_number, text) for every line added between merge-base(base, head) and head."""
    diff = _git(repo, "diff", "--no-color", "--no-ext-diff", "-U0", f"{base}...{head}")
    path, line_no = None, 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            # A deleted file has no new side. Any other header shape (e.g. a quoted name) is still scanned.
            path = None if line == "+++ /dev/null" else (line[6:] if line.startswith("+++ b/") else line[4:])
        elif line.startswith("@@"):
            line_no = int(re.match(r"@@ -\S+ \+(\d+)", line).group(1))
        elif line.startswith("+") and path is not None:
            yield path, line_no, line[1:]
            line_no += 1


def check(repo: Path, base: str, head: str) -> list[str]:
    findings = []
    log = _git(repo, "log", "--format=%H%x00%ae%x00%ce%x00%B%x1e", f"{base}..{head}")
    for record in filter(str.strip, log.split("\x1e")):
        sha, author, committer, message = record.strip("\n").split("\x00", 3)
        if not identity_allowed(author):
            findings.append(f"commit {sha[:12]}: author e-mail is not a GitHub noreply address")
        if not identity_allowed(committer):
            findings.append(f"commit {sha[:12]}: committer e-mail is not a GitHub noreply address")
        for problem in text_problems(message):
            findings.append(f"commit {sha[:12]}: message contains a {problem}")
    private_names = _private_names()
    for name in _git(repo, "diff", "--name-only", "--diff-filter=AR", f"{base}...{head}").splitlines():
        if private_names.search(name):
            findings.append(f"{name}: private file name")
    for path, line_no, text in added_lines(repo, base, head):
        if path in CONTENT_EXEMPT:
            continue
        for problem in text_problems(text):
            findings.append(f"{path}:{line_no}: {problem}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--repo", default=str(ROOT))
    args = parser.parse_args(argv)
    findings = check(Path(args.repo), args.base, args.head)
    for finding in findings:
        print(finding)
    print(f"public hygiene: {'ok' if not findings else f'{len(findings)} finding(s)'}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
