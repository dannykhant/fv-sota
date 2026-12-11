"""Tests for the 10 executable Python -> Dafny examples."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import toy_harness as harness  # noqa: E402
from examples.catalog import EXAMPLES  # noqa: E402
from examples.wrong import WRONG_EXAMPLES, get_wrong  # noqa: E402
from transpiler.errors import TranspileError  # noqa: E402
from transpiler.patterns import transpile_example_bodies  # noqa: E402


def unsupported_python(rows: list[int]) -> set[int]:
    return {row for row in rows}


def dafny_path() -> str | None:
    configured = os.environ.get("DAFNY")
    if configured:
        return configured
    return shutil.which("dafny")


class CatalogTests(unittest.TestCase):
    def test_exactly_ten_unique_examples(self) -> None:
        self.assertEqual(len(EXAMPLES), 10)
        self.assertEqual(len({example.name for example in EXAMPLES}), 10)

    def test_templates_exist(self) -> None:
        for example in EXAMPLES:
            self.assertTrue(example.template_path().is_file(), example.name)
            self.assertTrue(example.proof_template_path().is_file(), example.name)

    def test_render_is_deterministic_and_has_no_placeholders(self) -> None:
        for example in EXAMPLES:
            artifact, first = harness.render_example(example, harness.DEFAULT_OUT)
            _, second = harness.render_example(example, harness.DEFAULT_OUT)
            self.assertEqual(first, second, example.name)
            self.assertNotIn("$", first, example.name)
            self.assertIn("GENERATED PROOF ARTIFACT", first, example.name)
            self.assertTrue(artifact.is_file(), example.name)
            proof_artifact = artifact.with_name(artifact.stem + ".proofs.dfy")
            self.assertTrue(proof_artifact.is_file(), example.name)
            self.assertIn("lemma ", proof_artifact.read_text(), example.name)

    def test_transpiler_generates_both_sides(self) -> None:
        for example in EXAMPLES:
            artifact, text = harness.render_example(example, harness.DEFAULT_OUT)
            self.assertIn("function FnX", text, example.name)
            self.assertIn("function FnYCandidate", text, example.name)
            self.assertTrue(artifact.is_file(), example.name)

    def test_examples_do_not_use_source_annotations(self) -> None:
        for example in EXAMPLES:
            self.assertIsNotNone(example.source_path, example.name)
            text = example.source_path.resolve().read_text(encoding="utf-8")
            self.assertNotIn("#@", text, example.name)

    def test_adapter_is_transpiled_to_mapseq(self) -> None:
        example = next(e for e in EXAMPLES if e.name == "n_plus_one")
        _, text = harness.render_example(example, harness.DEFAULT_OUT)
        self.assertIn(
            "MapSeq((parent_id: int) => ChildrenOf(rows, parent_id), ids)",
            text,
        )

    def test_unreviewed_python_is_rejected(self) -> None:
        example = next(e for e in EXAMPLES if e.name == "n_plus_one")
        with self.assertRaises(TranspileError):
            transpile_example_bodies(
                example.name, unsupported_python, "fn_x", example.dafny_helpers
            )

    def test_cli_lists_all_examples(self) -> None:
        result = subprocess.run(
            [sys.executable, str(ROOT / "toy_harness.py"), "list", "--json"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
            cwd=str(ROOT),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual([item["name"] for item in payload], [e.name for e in EXAMPLES])


class DifferentialTests(unittest.TestCase):
    def test_all_safe_cases_match_and_negative_cases_diverge(self) -> None:
        for example in EXAMPLES:
            with self.subTest(example=example.name):
                result = harness.run_differential(example)
                self.assertTrue(result["safe_ok"], result)
                self.assertTrue(result["negative_ok"], result)

    def test_n_plus_one_reduces_query_count(self) -> None:
        example = next(e for e in EXAMPLES if e.name == "n_plus_one")
        result = harness.run_differential(example)
        reduced = [
            case
            for case in result["cases"]
            if case["queries_x"] > case["queries_y"]
        ]
        self.assertGreaterEqual(len(reduced), 4)

    def test_composite_key_reduces_query_count(self) -> None:
        example = next(e for e in EXAMPLES if e.name == "composite_key_batch_lookup")
        result = harness.run_differential(example)
        reduced = [
            case
            for case in result["cases"]
            if case["queries_x"] > case["queries_y"]
        ]
        self.assertGreaterEqual(len(reduced), 3)


class WrongExampleTests(unittest.TestCase):
    def test_wrong_examples_are_registered(self) -> None:
        self.assertEqual(len(WRONG_EXAMPLES), 3)
        self.assertEqual(len({wrong.name for wrong in WRONG_EXAMPLES}), 3)
        for wrong in WRONG_EXAMPLES:
            self.assertEqual(get_wrong(wrong.name).name, wrong.name)

    def test_wrong_examples_render(self) -> None:
        for wrong in WRONG_EXAMPLES:
            artifact, text = harness.render_example(
                wrong.example, harness.DEFAULT_WRONG_OUT
            )
            self.assertNotIn("$", text, wrong.name)
            self.assertIn("function FnYCandidate", text, wrong.name)
            self.assertTrue(artifact.is_file(), wrong.name)

    def test_cli_lists_wrong_examples(self) -> None:
        result = subprocess.run(
            [sys.executable, str(ROOT / "toy_harness.py"), "list-wrong", "--json"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
            cwd=str(ROOT),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual([item["name"] for item in payload], [w.name for w in WRONG_EXAMPLES])


class DafnyExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dafny = dafny_path()
        if not cls.dafny or os.environ.get("SKIP_DAFNY_EXAMPLE_VERIFY") == "1":
            raise unittest.SkipTest("dafny not available or SKIP_DAFNY_EXAMPLE_VERIFY=1")

    def test_all_examples_are_proved(self) -> None:
        for example in EXAMPLES:
            with self.subTest(example=example.name):
                report = harness.run_example(
                    example,
                    harness.DEFAULT_OUT,
                    self.dafny,
                    timeout=180,
                )
                self.assertEqual(
                    report["status"],
                    "PROVED",
                    harness.human_summary(report),
                )

    def test_all_wrong_examples_are_rejected(self) -> None:
        for wrong in WRONG_EXAMPLES:
            with self.subTest(wrong=wrong.name):
                report = harness.run_wrong_example(
                    wrong,
                    harness.DEFAULT_WRONG_OUT,
                    self.dafny,
                    timeout=180,
                )
                self.assertEqual(
                    report["status"],
                    "REJECTED",
                    harness.human_wrong_summary(report),
                )

    def test_cli_run_one_json(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "toy_harness.py"),
                "run",
                "n_plus_one",
                "--json",
                "--dafny",
                self.dafny,
            ],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
            cwd=str(ROOT),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["examples"][0]["status"], "PROVED")
        self.assertNotIn("differential", payload["examples"][0])
        report = payload["examples"][0]
        self.assertTrue(pathlib.Path(report["proof_sidecar"]).is_file())
        self.assertEqual(len(report["proof_sidecar_hash"]), 64)
        self.assertEqual(len(report["model_hash"]), 64)
        self.assertNotEqual(report["artifact_hash"], report["model_hash"])


if __name__ == "__main__":
    unittest.main()
