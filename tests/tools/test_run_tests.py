"""tools/run_tests.py: per-category reporting of a synthetic suite (no real tests are re-run)."""

from __future__ import annotations

import importlib.util
import io
import unittest
from pathlib import Path

RUNNER_PATH = Path(__file__).resolve().parents[2] / "tools" / "run_tests.py"


def load_runner():
    spec = importlib.util.spec_from_file_location("run_tests_under_test", RUNNER_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _synthetic_cases():
    """Defined inside a function so unittest discovery never collects these deliberately failing cases."""

    class _Public(unittest.TestCase):
        def test_passes(self):
            pass

        def test_fails(self):
            self.fail("deliberate")

        def test_subtest_fails(self):
            for i in range(2):
                with self.subTest(i=i):
                    self.assertEqual(i, 0)

    class _Restricted(unittest.TestCase):
        __test_category__ = "RESTRICTED-DATA"

        @unittest.skip("RESTRICTED-DATA: synthetic reason")
        def test_skipped(self):
            pass

    class _BrokenFixture(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            raise RuntimeError("deliberate fixture error")

        def test_never_runs(self):
            pass

    class _MethodOverridesClass(unittest.TestCase):
        __test_category__ = "EXPERIMENTAL"

        def test_class_category(self):
            pass

        def test_method_category(self):
            pass

        test_method_category.__test_category__ = "NETWORK"

    return (_Public, _Restricted, _BrokenFixture, _MethodOverridesClass)


class RunTestsReporterTest(unittest.TestCase):
    def setUp(self):
        self.runner = load_runner()
        loader = unittest.TestLoader()
        suite = unittest.TestSuite(loader.loadTestsFromTestCase(c) for c in _synthetic_cases())
        self.result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=self.runner.CategoryResult).run(suite)

    def outcome(self, name):
        return next(v for k, v in self.result.outcomes.items() if k.endswith(name))

    def test_each_outcome_is_recorded_under_its_category(self):
        self.assertEqual(self.outcome("_Public.test_passes"), ("PUBLIC", "passed"))
        self.assertEqual(self.outcome("_Public.test_fails"), ("PUBLIC", "failed"))
        self.assertEqual(self.outcome("_Restricted.test_skipped"), ("RESTRICTED-DATA", "skipped"))
        self.assertEqual(self.outcome("_MethodOverridesClass.test_class_category"), ("EXPERIMENTAL", "passed"))
        self.assertEqual(self.outcome("_MethodOverridesClass.test_method_category"), ("NETWORK", "passed"))

    def test_a_failing_subtest_marks_the_test_failed_not_passed(self):
        self.assertEqual(self.outcome("_Public.test_subtest_fails"), ("PUBLIC", "failed"))

    def test_fixture_errors_are_reported_and_fail_the_run(self):
        self.assertEqual(len(self.result.fixture_errors), 1)
        self.assertIn("_BrokenFixture", self.result.fixture_errors[0])
        self.assertFalse(self.result.wasSuccessful())

    def test_summary_counts_skips_separately_and_prints_every_skip_reason(self):
        text = self.runner.summarize(self.result)
        self.assertIn("RESTRICTED-DATA: synthetic reason", text)
        self.assertIn("they are not passes", text)
        total = next(line for line in text.splitlines() if line.startswith("TOTAL")).split()
        # tests passed failed errors skipped xfail xpass
        self.assertEqual(total[1:], ["6", "3", "2", "0", "1", "0", "0"])


if __name__ == "__main__":
    unittest.main()
