"""Tests for reviewed Python adapter -> Dafny model lowering."""

from __future__ import annotations

import pathlib
import sys
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from examples.catalog import EXAMPLES  # noqa: E402
from examples.wrong import WRONG_EXAMPLES  # noqa: E402
from transpiler.errors import TranspileError  # noqa: E402
from transpiler.patterns import transpile_example_bodies  # noqa: E402
from transpiler.sidecar import validate_proof_sidecar  # noqa: E402
from transpiler.sql import parse_query  # noqa: E402


class ApprovedAdapterTests(unittest.TestCase):
    def test_all_example_adapters_are_admitted(self) -> None:
        for example in EXAMPLES:
            with self.subTest(example=example.name):
                fn_x = transpile_example_bodies(
                    example.name, example.fn_x, "fn_x", example.dafny_helpers
                )
                fn_y = transpile_example_bodies(
                    example.name, example.fn_y, "fn_y", example.dafny_helpers
                )
                self.assertTrue(fn_x.strip(), example.name)
                self.assertTrue(fn_y.strip(), example.name)

    def test_n_plus_one_outputs_match_reviewed_model(self) -> None:
        example = next(e for e in EXAMPLES if e.name == "n_plus_one")
        self.assertIn(
            "MapSeq((parent_id: int) => ChildrenOf(rows, parent_id), ids)",
            transpile_example_bodies(
                example.name, example.fn_x, "fn_x", example.dafny_helpers
            ),
        )
        self.assertIn(
            "LookupAll(BuildMap(Fetch(rows, ids)), ids)",
            transpile_example_bodies(
                example.name, example.fn_y, "fn_y", example.dafny_helpers
            ),
        )

    def test_wrong_adapters_get_distinct_models_from_their_bodies(self) -> None:
        rendered = {}
        for wrong in WRONG_EXAMPLES:
            rendered[wrong.name] = transpile_example_bodies(
                "n_plus_one",
                wrong.example.fn_y,
                "fn_y",
                wrong.example.dafny_helpers,
            )
        self.assertIn("mapping[parent_id]", rendered["wrong_missing_default"])
        self.assertIn("Filter(", rendered["wrong_drop_empty_groups"])
        self.assertNotIn("if |ids| == 0", rendered["wrong_no_empty_guard"])


class RejectionTests(unittest.TestCase):
    def test_unreviewed_function_is_rejected(self) -> None:
        def fn_bad(conn, params):
            return []

        example = next(e for e in EXAMPLES if e.name == "n_plus_one")
        with self.assertRaises(TranspileError) as caught:
            transpile_example_bodies(
                example.name, fn_bad, "fn_x", example.dafny_helpers
            )
        self.assertEqual(caught.exception.rule, "unreviewed-function-shape")

    def test_behavior_change_to_approved_fn_x_is_rejected(self) -> None:
        example = next(e for e in EXAMPLES if e.name == "n_plus_one")
        mutated = '''def fn_x(conn, params):
    result = []
    for parent_id in params["parent_ids"]:
        rows = conn.execute(
            "SELECT id FROM child WHERE parent_id = ? ORDER BY id",
            (parent_id,),
        ).fetchall()
        result.append([])
    return result
'''
        with patch("inspect.getsource", return_value=mutated):
            with self.assertRaises(TranspileError) as caught:
                transpile_example_bodies(
                    example.name, example.fn_x, "fn_x", example.dafny_helpers
                )
        self.assertEqual(caught.exception.rule, "unreviewed-function-shape")

    def test_behavior_change_to_approved_fn_y_is_rejected(self) -> None:
        example = next(e for e in EXAMPLES if e.name == "n_plus_one")
        mutated = '''def fn_y(conn, params):
    parent_ids = params["parent_ids"]
    if not parent_ids:
        return []
    placeholders = ",".join("?" for _ in parent_ids)
    rows = conn.execute(
        f"SELECT parent_id, id FROM child WHERE parent_id IN ({placeholders}) "
        "ORDER BY parent_id, id",
        tuple(parent_ids),
    ).fetchall()
    return []
'''
        with patch("inspect.getsource", return_value=mutated):
            with self.assertRaises(TranspileError) as caught:
                transpile_example_bodies(
                    example.name, example.fn_y, "fn_y", example.dafny_helpers
                )
        self.assertEqual(caught.exception.rule, "unreviewed-function-shape")

    def test_wrong_role_is_rejected(self) -> None:
        example = EXAMPLES[0]
        with self.assertRaises(TranspileError):
            transpile_example_bodies(
                example.name, example.fn_x, "fn_z", example.dafny_helpers
            )

    def test_unknown_pattern_is_rejected(self) -> None:
        example = EXAMPLES[0]
        with self.assertRaises(TranspileError):
            transpile_example_bodies(
                "no_such_pattern", example.fn_x, "fn_x", example.dafny_helpers
            )


class SqlParserTests(unittest.TestCase):
    def test_point_and_in_shapes(self) -> None:
        spec = parse_query("SELECT id FROM child WHERE parent_id = ? ORDER BY id")
        self.assertEqual(spec.where_kind, "point-eq-parent")
        spec = parse_query(
            "SELECT parent_id, id FROM child WHERE parent_id IN (...) "
            "ORDER BY parent_id, id"
        )
        self.assertEqual(spec.where_kind, "in-parent")

    def test_union_shape(self) -> None:
        spec = parse_query(
            "SELECT id FROM product WHERE price < ? UNION "
            "SELECT id FROM product WHERE stock = 0 ORDER BY id"
        )
        self.assertEqual(spec.kind, "union")
        self.assertEqual(
            {b.where_kind for b in spec.branches}, {"lt-price", "eq-stock-zero"}
        )

    def test_unsupported_where_is_rejected(self) -> None:
        with self.assertRaises(TranspileError):
            parse_query("SELECT id FROM child WHERE sleep(1) ORDER BY id")


class ProofSidecarTests(unittest.TestCase):
    def test_lemma_sidecar_is_admitted(self) -> None:
        validate_proof_sidecar(
            "lemma Identity(x: int)\n  ensures x == x\n{\n  assert x == x;\n}"
        )

    def test_assumptions_are_rejected(self) -> None:
        with self.assertRaises(TranspileError):
            validate_proof_sidecar("lemma Unsound() ensures false { assume false; }")

    def test_bodiless_lemma_is_rejected(self) -> None:
        with self.assertRaises(TranspileError):
            validate_proof_sidecar("lemma AxiomLike() ensures false")

    def test_top_level_function_is_rejected(self) -> None:
        with self.assertRaises(TranspileError):
            validate_proof_sidecar("function F(): bool { true }")


if __name__ == "__main__":
    unittest.main()
