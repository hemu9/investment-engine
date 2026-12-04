"""Point-of-use pin checks for the metadata/snapshot slice (research only; standard library; reads local files only).

A pin is a sha256 of a file's bytes, or a recorded runtime identity. These checks show that the files and runtime in
use are byte-identical to what a preregistration names. They do not show who wrote a preregistration or an
authorization record, and they establish no authenticity: that rests on the owner's recorded decision and review.

  code pins     REPO-relative source path -> sha256. Every pinned file must exist and match, and every module of this
                repository loaded in the current process must be pinned and match (so an unpinned or substituted
                module is refused, not only a changed pinned file). The check reads the file on disk at the time of
                the check; a change between import and check, or after the check, is not detectable here.
                Self-review round 7 (2026-11-03): a loaded module counts whatever its file type (source, sourceless
                bytecode or extension module) and also when it is reached through a symbolic link whose target lies
                outside the repository (SR7-4); and a file or package in one of the repository's import directories
                that carries a standard-library module's name is refused, because an import made after the check
                (the first live request imports `stringprep` and `unicodedata` to encode the host name) would load
                it in place of the standard library (SR7-5).
                Self-review round 11 (2026-11-03): the interpreter runs a source module's cached bytecode whenever the
                cache records the source's current modification time and size, and never compares content, so an edit
                of the same size made and undone within one second (or a copy that keeps modification times) can leave
                other code running while the source matches its pin. The cached bytecode of every loaded repository
                source module is therefore compared with the code compiled from the source's current bytes (SR11-1).
  input pins    path -> sha256, relative to REPO, or to the run root when the preregistration says so (synthetic).
  runtime       the Python implementation and version, and the platform (which selects the live clock).
"""
import hashlib
import importlib.machinery
import importlib.util
import marshal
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


def repo_relative(path, repo=None):
    """The path's REPO-relative name if it lies in the repository, as named (abspath) or as resolved (realpath);
    else None. A file reached through a symbolic link inside the repository keeps its repository name (SR7-4)."""
    root = repo or REPO
    for p, r in ((os.path.abspath(path), os.path.abspath(root)), (os.path.realpath(path), os.path.realpath(root))):
        if p.startswith(r + os.sep):
            return os.path.relpath(p, r)
    return None


def loaded_repo_modules(repo=None):
    """REPO-relative path -> sha256 for every module loaded from this repository in this process: source files,
    sourceless bytecode and extension modules alike (SR7-4: only .py files were counted before)."""
    out = {}
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if not isinstance(f, str):
            continue
        rel = repo_relative(f, repo)
        if rel is not None and os.path.isfile(f):
            out[rel] = sha_file(f)
    return dict(sorted(out.items()))


MODULE_SUFFIXES = sorted(set(importlib.machinery.SOURCE_SUFFIXES + importlib.machinery.BYTECODE_SUFFIXES +
                             importlib.machinery.EXTENSION_SUFFIXES), key=len, reverse=True)


def stdlib_shadows(repo=None):
    """SR7-5: REPO-relative names of modules or packages, in this process's import directories inside the repository,
    that carry a standard-library module's name. Those directories precede the standard library on sys.path, so any
    later first import of that name (after the point-of-use check) would load the repository file instead."""
    out = set()
    for entry in dict.fromkeys(p for p in sys.path if p):
        if repo_relative(os.path.join(entry, "x"), repo) is None or not os.path.isdir(entry):
            continue
        for n in os.listdir(entry):
            full = os.path.join(entry, n)
            name = next((n[:-len(s)] for s in MODULE_SUFFIXES if n.endswith(s)), None)
            if name is None and os.path.isdir(full) and any(
                    os.path.isfile(os.path.join(full, "__init__" + s)) for s in MODULE_SUFFIXES):
                name = n
            if name in sys.stdlib_module_names:
                out.add(repo_relative(full, repo))
    return sorted(out)



def cached_bytecode_mismatches(repo=None):
    """SR11-1: REPO-relative paths of loaded source modules whose cached bytecode differs from the code compiled from
    the source's current bytes, where the interpreter would run that cache: a timestamp cache that records the source's
    current modification time and size, or a hash-based cache. A cache that records another time or size is skipped:
    the interpreter recompiles from the source instead. Code objects compare by content, not by file name."""
    out = []
    for m in list(sys.modules.values()):
        spec = getattr(m, "__spec__", None)
        origin, cached = getattr(spec, "origin", None), getattr(spec, "cached", None)
        if not (isinstance(origin, str) and isinstance(cached, str)) or \
                not origin.endswith(tuple(importlib.machinery.SOURCE_SUFFIXES)):
            continue
        rel = repo_relative(origin, repo)
        if rel is None or not os.path.isfile(origin) or not os.path.isfile(cached):
            continue
        with open(cached, "rb") as f:
            data = f.read()
        if len(data) < 16 or data[:4] != importlib.util.MAGIC_NUMBER:
            continue                                   # not a cache this interpreter reads
        st = os.stat(origin)
        if int.from_bytes(data[4:8], "little") == 0 and (
                int.from_bytes(data[8:12], "little") != int(st.st_mtime) & 0xFFFFFFFF or
                int.from_bytes(data[12:16], "little") != st.st_size & 0xFFFFFFFF):
            continue                                   # stale by its own record: recompiled from the source
        with open(origin, "rb") as f:
            src = f.read()
        try:
            same = marshal.loads(data[16:]) == compile(src, origin, "exec", dont_inherit=True)
        except Exception:
            same = False
        if not same:
            out.append(rel)
    return sorted(out)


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
    problems += [f"CACHED_BYTECODE_MISMATCH {rel}" for rel in cached_bytecode_mismatches(root)]
    problems += [f"STDLIB_NAME_SHADOWED {rel}" for rel in stdlib_shadows(root)]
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
