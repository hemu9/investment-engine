"""Point-of-use pin checks for the metadata/snapshot slice (research only; standard library; reads local files only).

A pin is a sha256 of a file's bytes, or a recorded runtime identity. These checks show that the files and runtime in
use are byte-identical to what a preregistration names. They do not show who wrote a preregistration or an
authorization record, and they establish no authenticity: that rests on the owner's recorded decision and review.

  code pins     REPO-relative source path -> sha256. Every pinned file must exist and match, and every module of this
                repository loaded in the current process must be pinned and match (so an unpinned or substituted
                module is refused, not only a changed pinned file). The check reads the file on disk at the time of
                the check; a change between import and check, or after the check, is not detectable here.
  input pins    path -> sha256, relative to REPO, or to the run root when the preregistration says so (synthetic).
  runtime       the Python implementation and version, and the platform (which selects the live clock).
"""
import hashlib
import os
import platform
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def runtime():
    return {"implementation": platform.python_implementation(), "version": platform.python_version(),
            "platform": sys.platform}


def loaded_repo_modules(repo=None):
    """REPO-relative source path -> sha256 for every module loaded from this repository in this process."""
    root = os.path.realpath(repo or REPO)
    out = {}
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if not f or not f.endswith(".py"):
            continue
        real = os.path.realpath(f)
        if real.startswith(root + os.sep) and os.path.isfile(real):
            out[os.path.relpath(real, root)] = sha_file(real)
    return dict(sorted(out.items()))


def check_code(pins, repo=None):
    root = repo or REPO
    problems = []
    if not isinstance(pins, dict) or not pins:
        return ["CODE_PINS_MISSING"]
    for rel, want in sorted(pins.items()):
        p = os.path.join(root, rel)
        if not os.path.isfile(p):
            problems.append(f"CODE_PIN_MISSING_FILE {rel}")
        elif sha_file(p) != want:
            problems.append(f"CODE_PIN_MISMATCH {rel}")
    for rel, got in loaded_repo_modules(root).items():
        if rel not in pins:
            problems.append(f"UNPINNED_MODULE_LOADED {rel}")
        elif pins[rel] != got and f"CODE_PIN_MISMATCH {rel}" not in problems:
            problems.append(f"CODE_PIN_MISMATCH {rel}")
    return problems


def check_inputs(pins, base):
    problems = []
    for rel, want in sorted((pins or {}).items()):
        p = os.path.join(base, rel)
        if not os.path.isfile(p):
            problems.append(f"INPUT_PIN_MISSING_FILE {rel}")
        elif sha_file(p) != want:
            problems.append(f"INPUT_PIN_MISMATCH {rel}")
    return problems


def check_runtime(pinned):
    return [] if pinned == runtime() else [f"RUNTIME_MISMATCH pinned {pinned} != running {runtime()}"]
