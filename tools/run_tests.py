"""Run the test suite and report results per test category.

    python tools/run_tests.py        # from the repository root; same discovery as
                                     # `python -m unittest discover -s tests -t .`

The exit status is unittest's: 0 only if nothing failed or errored. A skipped
test did not run and is never counted as a pass. Categories and how they are
assigned are defined in tests/categories.py. Every skip reason is printed, so
no test is excluded silently.
"""

from __future__ import annotations

import collections
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ("passed", "failed", "errors", "skipped", "expected_failures", "unexpected_successes")
LABELS = ("passed", "failed", "errors", "skipped", "xfail", "xpass")


def category_of(test: unittest.TestCase, default: str = "PUBLIC") -> str:
    method = getattr(test, getattr(test, "_testMethodName", ""), None)
    for owner in (method, type(test), sys.modules.get(type(test).__module__)):
        category = getattr(owner, "__test_category__", None)
        if category:
            return category
    return default


class CategoryResult(unittest.TextTestResult):
    """Records one outcome per test, plus errors raised outside any test (setUpClass, setUpModule)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes: dict[str, tuple[str, str]] = {}
        self.fixture_errors: list[str] = []
        self.skip_reasons: collections.Counter = collections.Counter()

    def _record(self, test, outcome):
        if isinstance(test, unittest.TestCase):
            self.outcomes[test.id()] = (category_of(test), outcome)
        else:  # unittest's _ErrorHolder for class/module fixtures
            self.fixture_errors.append(str(test))

    def addSuccess(self, test):
        super().addSuccess(test)
        if test.id() not in self.outcomes:  # a failed subtest already recorded the test as failed
            self._record(test, "passed")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test, "failed")

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test, "errors")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.skip_reasons[reason] += 1
        self._record(test, "skipped")

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._record(test, "expected_failures")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._record(test, "unexpected_successes")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            failed = issubclass(err[0], test.failureException)
            self.outcomes[test.id()] = (category_of(test), "failed" if failed else "errors")


def summarize(result: CategoryResult) -> str:
    table: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for category, outcome in result.outcomes.values():
        table[category][outcome] += 1
    header = f"{'category':<16}{'tests':>7}" + "".join(f"{label:>9}" for label in LABELS)
    rows = [header]
    for category in sorted(table):
        counts = table[category]
        rows.append(f"{category:<16}{sum(counts.values()):>7}" + "".join(f"{counts[o]:>9}" for o in OUTCOMES))
    total = collections.Counter()
    for counts in table.values():
        total.update(counts)
    rows.append(f"{'TOTAL':<16}{sum(total.values()):>7}" + "".join(f"{total[o]:>9}" for o in OUTCOMES))
    if result.fixture_errors:
        rows.append(f"errors outside any test (class/module fixtures): {len(result.fixture_errors)}")
        rows.extend(f"  {name}" for name in result.fixture_errors)
    if result.skip_reasons:
        rows.append("skip reasons (skipped tests did not run; they are not passes):")
        rows.extend(f"  {count:>5}  {reason}" for reason, count in sorted(result.skip_reasons.items()))
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    sys.path.insert(0, str(ROOT))
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    runner = unittest.TextTestRunner(resultclass=CategoryResult, verbosity=1)
    result = runner.run(suite)
    print("\nResults by category (tests/categories.py):")
    print(summarize(result))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
