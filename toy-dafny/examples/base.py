"""Shared case model for the 10 executable Python -> Dafny examples."""

from __future__ import annotations

import hashlib
import os
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from string import Template
from typing import Any, Callable, Mapping

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_TEMPLATE_DIR = ROOT / "templates" / "examples"
PATTERN_LIB = ROOT / "templates" / "optimizations" / "PatternLib.dfy"
TEMPLATE_VERSION = "0.1.0"


@dataclass(frozen=True)
class Case:
    """One deterministic differential test case."""

    name: str
    rows: Any
    params: Mapping[str, Any] = field(default_factory=dict)
    note: str = ""
    expect_divergence: bool = False


@dataclass(frozen=True)
class Example:
    """A Python fnX/fnY pair plus the Dafny template that proves its rewrite."""

    name: str
    kb_id: int
    kb_name: str
    template_name: str
    observation: str
    sql_contract: str
    schema: str
    seed: Callable[[sqlite3.Connection, Any], None]
    fn_x: Callable[[sqlite3.Connection, Mapping[str, Any]], Any]
    fn_y: Callable[[sqlite3.Connection, Mapping[str, Any]], Any]
    dafny_param_types: Mapping[str, str]
    dafny_return_type: str
    dafny_helpers: Mapping[str, str]
    cases: tuple[Case, ...]
    negative_cases: tuple[Case, ...] = ()
    dafny_vars: Mapping[str, Any] = field(default_factory=dict)
    source_path: Path | None = None
    notes: str = ""
    transpiler_pattern: str | None = None

    def template_path(self) -> Path:
        return EXAMPLE_TEMPLATE_DIR / f"{self.template_name}.dfy.tmpl"

    def proof_template_path(self) -> Path:
        return EXAMPLE_TEMPLATE_DIR / f"{self.template_name}.proofs.dfy.tmpl"

    def source_hash(self) -> str:
        data = self.source_path.resolve().read_bytes() if self.source_path else b""
        return hashlib.sha256(data).hexdigest()

    def schema_hash(self) -> str:
        return hashlib.sha256(self.schema.encode("utf-8")).hexdigest()

    def render_artifacts(self, output_path: Path) -> tuple[str, str]:
        """Render the Dafny model and its separate checked proof sidecar."""
        template = Template(self.template_path().read_text(encoding="utf-8"))
        proof_template = Template(
            self.proof_template_path().read_text(encoding="utf-8")
        )
        lib_include = Path(os.path.relpath(PATTERN_LIB, output_path.parent)).as_posix()
        proof_path = output_path.with_name(output_path.stem + ".proofs.dfy")
        from transpiler.patterns import transpile_example_bodies

        pattern = self.transpiler_pattern or self.name
        fn_x_body = transpile_example_bodies(
            pattern, self.fn_x, "fn_x", self.dafny_helpers
        )
        fn_y_body = transpile_example_bodies(
            pattern, self.fn_y, "fn_y", self.dafny_helpers
        )
        values: dict[str, Any] = {
            "example_name": self.name,
            "kb_id": str(self.kb_id),
            "kb_name": self.kb_name,
            "observation": self.observation,
            "sql_contract": self.sql_contract,
            "source_hash": self.source_hash(),
            "schema_hash": self.schema_hash(),
            "template_version": TEMPLATE_VERSION,
            "lib_include": lib_include,
            "proof_include": proof_path.name,
            "fn_x_body": fn_x_body,
            "fn_y_body": fn_y_body,
            **self.dafny_vars,
        }
        model_text = template.substitute(values)
        proof_text = proof_template.substitute(values)
        from transpiler.sidecar import validate_proof_sidecar

        validate_proof_sidecar(proof_text, name=proof_path.name)
        return model_text, proof_text

    def render(self, output_path: Path) -> str:
        """Render the main model artifact (which includes its proof sidecar)."""
        return self.render_artifacts(output_path)[0]
