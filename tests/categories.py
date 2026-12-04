"""Test categories (CLAUDE.md, "Public repository standards": test integrity).

Every test belongs to exactly one category:

- PUBLIC: runs on a fresh public clone, offline. This is the default.
- RESTRICTED-DATA: needs data that a public clone does not have.
  Today that is only `data/corpus_v1/`, which holds git-ignored third-party
  source text.
- NETWORK: needs network access. There are none today, and CI blocks sockets
  so that an accidental network dependency fails loudly.
- EXPERIMENTAL: integrity checks on a specific preregistered research
  record, such as the Corpus V2 preregistrations and their freeze ledger.
  These run publicly.

A test's category is the first `__test_category__` found on its method, its
class, or its module; if none is set, it is PUBLIC. `tools/run_tests.py`
reports results per category.

`requires_corpus_v1` marks a class or method RESTRICTED-DATA. When the corpus
is absent, the test is skipped visibly, with a reason that starts with
"RESTRICTED-DATA". It is never silently dropped and never reported as a pass.
Set IE_REQUIRE_RESTRICTED_DATA=1 to turn a missing corpus into a failure
instead of a skip; use this before relying on a restricted-data result. Set
IE_CORPUS_V1_DIR to read the corpus from somewhere other than
`data/corpus_v1/`.

Assertions are unaffected: these markers only decide whether a test runs.
"""

from __future__ import annotations

import os
import unittest
from pathlib import Path

PUBLIC = "PUBLIC"
RESTRICTED_DATA = "RESTRICTED-DATA"
NETWORK = "NETWORK"
EXPERIMENTAL = "EXPERIMENTAL"
CATEGORIES = (PUBLIC, RESTRICTED_DATA, NETWORK, EXPERIMENTAL)

_REPO_ROOT = Path(__file__).resolve().parents[1]
CORPUS_V1_DIR = Path(os.environ["IE_CORPUS_V1_DIR"]) if os.environ.get("IE_CORPUS_V1_DIR") else _REPO_ROOT / "data" / "corpus_v1"

CORPUS_V1_SKIP_REASON = (
    f"{RESTRICTED_DATA}: data/corpus_v1 is absent (git-ignored third-party source text; "
    "see README 'Running the tests')"
)


def corpus_v1_available() -> bool:
    return (CORPUS_V1_DIR / "manifest.json").is_file()


def restricted_data_required() -> bool:
    return os.environ.get("IE_REQUIRE_RESTRICTED_DATA") == "1"


def requires_corpus_v1(test_item):
    """Mark a test class or method RESTRICTED-DATA, and skip it with a visible reason when the corpus is absent."""
    test_item.__test_category__ = RESTRICTED_DATA
    if corpus_v1_available() or restricted_data_required():
        return test_item
    return unittest.skip(CORPUS_V1_SKIP_REASON)(test_item)
