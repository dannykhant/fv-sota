"""Tests for the standalone CrossHair SQLite comparison harness."""

from __future__ import annotations

import sys
import unittest
from importlib.util import find_spec
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from crosshair_harness import (  # noqa: E402
    INPUT_SPECS,
    _status,
    _target_source,
    run_adapter,
    run_diffbehavior,
)
from examples.catalog import EXAMPLES  # noqa: E402
from examples.wrong import WRONG_ADAPTERS  # noqa: E402


class CrossHairHarnessTests(unittest.TestCase):
    def test_targets_cover_examples_and_wrong_candidates(self) -> None:
        expected = {example.name for example in EXAMPLES}
        expected.update(WRONG_ADAPTERS)
        self.assertEqual(set(INPUT_SPECS), expected)

    def test_generated_targets_are_typed_and_compare_both_adapters(self) -> None:
        source = _target_source("n_plus_one")
        self.assertIn("rows: list[tuple[int, int]]", source)
        self.assertIn("parent_ids: list[int]", source)
        self.assertIn("run_adapter('n_plus_one', 'fn_x'", source)
        self.assertIn("run_adapter('n_plus_one', 'fn_y'", source)

    def test_pair_assumptions_can_be_disabled(self) -> None:
        self.assertIn("assert limit >= 0", _target_source("limit_top_n"))
        self.assertNotIn(
            "assert limit >= 0",
            _target_source("limit_top_n", include_out_of_domain=True),
        )
        self.assertIn("key is not None", _target_source("not_in_anti_join"))

    def test_adapter_runner_builds_a_fresh_sqlite_database(self) -> None:
        expected = [[10], []]
        rows = [(1, 10)]
        params = {"parent_ids": [1, 2]}
        self.assertEqual(run_adapter("n_plus_one", "fn_x", rows, params), expected)
        self.assertEqual(run_adapter("n_plus_one", "fn_y", rows, params), expected)

    def test_status_distinguishes_difference_from_no_difference(self) -> None:
        self.assertEqual(
            _status(0, "No differences found. (attempted 12 iterations)"),
            "NO_DIFFERENCES_FOUND",
        )
        self.assertEqual(
            _status(1, "Given: (ids=[]), fn_x: returns [], fn_y: returns [1]"),
            "DIFFERENCE_FOUND",
        )
        self.assertEqual(
            _status(1, "ModuleNotFoundError: No module named 'crosshair'"),
            "UNAVAILABLE",
        )
        self.assertEqual(_status(1, "unexpected tool failure"), "ERROR")

    @unittest.skipUnless(find_spec("crosshair"), "install the CrossHair optional dependency")
    def test_diffbehavior_finds_and_excludes_expected_differences(self) -> None:
        correct = run_diffbehavior("n_plus_one", per_condition_timeout=5)
        self.assertEqual(correct.status, "NO_DIFFERENCES_FOUND", correct.output)

        wrong = run_diffbehavior("wrong_missing_default", per_condition_timeout=5)
        self.assertEqual(wrong.status, "DIFFERENCE_FOUND", wrong.output)

        safe_not_in = run_diffbehavior("not_in_anti_join", per_condition_timeout=5)
        self.assertEqual(safe_not_in.status, "NO_DIFFERENCES_FOUND", safe_not_in.output)
        unsafe_not_in = run_diffbehavior(
            "not_in_anti_join", per_condition_timeout=5, include_out_of_domain=True
        )
        self.assertEqual(unsafe_not_in.status, "DIFFERENCE_FOUND", unsafe_not_in.output)


if __name__ == "__main__":
    unittest.main()
