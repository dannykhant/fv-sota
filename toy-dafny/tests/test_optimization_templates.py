"""Compatibility tests for the 31 Dafny optimization templates."""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEMPLATE_DIR = ROOT / "templates" / "optimizations"
REGISTRY_PATH = TEMPLATE_DIR / "registry.json"
KB_PATH = ROOT / "query_rewrite_methods.md"
LIB_PATH = TEMPLATE_DIR / "PatternLib.dfy"
RUNNER = ROOT / "run_optimization_templates.py"


def load_registry() -> dict:
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def kb_headings() -> list[tuple[int, str]]:
    text = KB_PATH.read_text(encoding="utf-8")
    return [
        (int(match.group(1)), match.group(2))
        for match in re.finditer(r"^##\s+(\d+)\.\s+([A-Z0-9_]+)\s*$", text, re.MULTILINE)
    ]


def dafny_path() -> str | None:
    configured = os.environ.get("DAFNY")
    if configured:
        return configured
    return shutil.which("dafny")


class RegistryTests(unittest.TestCase):
    def test_registry_covers_knowledge_base_exactly(self) -> None:
        registry = load_registry()
        got = [(t["kb_id"], t["kb_name"]) for t in registry["templates"]]
        self.assertEqual(got, kb_headings())

    def test_registry_files_exist_and_are_unique(self) -> None:
        registry = load_registry()
        files = [t["file"] for t in registry["templates"]]
        self.assertEqual(len(files), len(set(files)))
        for name in files:
            self.assertTrue((TEMPLATE_DIR / name).is_file(), name)
        self.assertTrue(LIB_PATH.is_file())

    def test_each_template_names_its_kb_section(self) -> None:
        for template in load_registry()["templates"]:
            text = (TEMPLATE_DIR / template["file"]).read_text(encoding="utf-8")
            header = re.compile(
                rf"// KB 0?{template['kb_id']}: {re.escape(template['kb_name'])}"
            )
            self.assertRegex(text, header, template["file"])

    def test_templates_are_concrete_dafny_not_unrendered_templates(self) -> None:
        for template in load_registry()["templates"]:
            text = (TEMPLATE_DIR / template["file"]).read_text(encoding="utf-8")
            self.assertNotIn("$", text, template["file"])

    def test_statuses_are_recognized(self) -> None:
        allowed = {
            "PROVED",
            "PROVED_WITH_ASSUMPTIONS",
            "COST_AND_EQUIVALENCE_PROVED",
            "POLICY_PROVED",
        }
        for template in load_registry()["templates"]:
            self.assertIn(template["proof_status"], allowed, template["file"])
            self.assertTrue(template["proof_kind"], template["file"])


class DafnyCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dafny = dafny_path()
        cls.skip_verify = os.environ.get("SKIP_DAFNY_TEMPLATE_VERIFY") == "1"
        if not cls.dafny or cls.skip_verify:
            raise unittest.SkipTest(
                "dafny not available or SKIP_DAFNY_TEMPLATE_VERIFY=1"
            )

    def verify(self, path: pathlib.Path, expect_success: bool) -> None:
        result = subprocess.run(
            [self.dafny, "verify", "--verify-included-files", str(path)],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
            cwd=str(path.parent),
        )
        output = "\n".join(part for part in (result.stdout, result.stderr) if part)
        if expect_success:
            self.assertEqual(result.returncode, 0, f"{path.name}\n{output}")
        else:
            self.assertNotEqual(
                result.returncode, 0, f"{path.name} unexpectedly verified\n{output}"
            )

    def test_shared_library_verifies(self) -> None:
        self.verify(LIB_PATH, expect_success=True)

    def test_all_technique_templates_verify(self) -> None:
        for template in load_registry()["templates"]:
            with self.subTest(kb_id=template["kb_id"], name=template["kb_name"]):
                self.verify(TEMPLATE_DIR / template["file"], expect_success=True)

    def test_runner_json_report_shape(self) -> None:
        result = subprocess.run(
            [sys.executable, str(RUNNER), "--json", "--only", "1"],
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
            cwd=str(ROOT),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["templates"]), 1)
        self.assertEqual(report["templates"][0]["kb_id"], 1)
        self.assertTrue(report["templates"][0]["ok"])


if __name__ == "__main__":
    unittest.main()
