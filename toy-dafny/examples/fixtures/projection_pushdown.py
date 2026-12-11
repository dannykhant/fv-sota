"""Test fixture and Dafny configuration for projection_pushdown."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.projection_pushdown import fn_x, fn_y

SCHEMA = "\nCREATE TABLE employee (\n    id INTEGER PRIMARY KEY,\n    name TEXT NOT NULL,\n    salary INTEGER NOT NULL,\n    secret TEXT NOT NULL\n);\n"
THRESHOLD = 100


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany(
        "INSERT INTO employee (id, name, salary, secret) VALUES (?, ?, ?, ?)", rows
    )
    conn.commit()


EXAMPLE = Example(
    name="projection_pushdown",
    kb_id=6,
    kb_name="PROJECTION_PUSHDOWN",
    template_name="projection_pushdown",
    observation="ordered (id, name) pairs for ids above the threshold",
    sql_contract="SELECT id, name FROM employee WHERE id > ? ORDER BY id",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"rows": "set<Wide>"},
    dafny_return_type="set<Pair>",
    dafny_helpers={
        "project_rows": "ProjectRows",
        "select_set": "SelectSet",
        "Pred": "Pred",
        "PairPred": "PairPred",
    },
    source_path=Path(__file__).resolve().parents[1] / "projection_pushdown.py",
    cases=(
        Case("empty_table", [], {"threshold": THRESHOLD}),
        Case(
            "mixed_rows",
            [(1, "ann", 1000, "s1"), (2, "bob", 2000, "s2"), (3, "cy", 3000, "s3")],
            {"threshold": THRESHOLD},
        ),
        Case(
            "boundary_rows",
            [
                (99, "low", 1000, "s1"),
                (100, "edge", 2000, "s2"),
                (101, "high", 3000, "s3"),
            ],
            {"threshold": THRESHOLD},
        ),
        Case(
            "no_matches",
            [(1, "ann", 1000, "s1"), (2, "bob", 2000, "s2")],
            {"threshold": THRESHOLD},
        ),
        Case(
            "secret_and_salary_not_observed",
            [(200, "zoe", 999, "hidden")],
            {"threshold": THRESHOLD},
        ),
    ),
    dafny_vars={"threshold": str(THRESHOLD)},
)
