"""Test fixture and Dafny configuration for predicate_pushdown."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.predicate_pushdown import fn_x, fn_y

SCHEMA = "\nCREATE TABLE item (\n    id INTEGER PRIMARY KEY,\n    price INTEGER NOT NULL,\n    active INTEGER NOT NULL\n);\n"
THRESHOLD = 50


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO item (id, price, active) VALUES (?, ?, ?)", rows)
    conn.commit()


EXAMPLE = Example(
    name="predicate_pushdown",
    kb_id=5,
    kb_name="PREDICATE_PUSHDOWN",
    template_name="predicate_pushdown",
    observation="ordered item ids that satisfy price > threshold and active",
    sql_contract="SELECT id FROM item WHERE price > ? AND active = 1 ORDER BY id",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"rows": "seq<Row>"},
    dafny_return_type="seq<Row>",
    dafny_helpers={"filter_rows": "Filter", "P": "P", "Q": "Q", "R": "R"},
    source_path=Path(__file__).resolve().parents[1] / "predicate_pushdown.py",
    cases=(
        Case("empty_table", [], {"threshold": THRESHOLD}),
        Case(
            "mixed_predicates",
            [(1, 10, 1), (2, 80, 1), (3, 80, 0), (4, 100, 1)],
            {"threshold": THRESHOLD},
        ),
        Case(
            "no_matches", [(1, 10, 1), (2, 20, 1), (3, 90, 0)], {"threshold": THRESHOLD}
        ),
        Case(
            "all_match", [(1, 60, 1), (2, 70, 1), (3, 80, 1)], {"threshold": THRESHOLD}
        ),
        Case(
            "threshold_boundary",
            [(1, 49, 1), (2, 50, 1), (3, 51, 1)],
            {"threshold": THRESHOLD},
        ),
    ),
    dafny_vars={"threshold": str(THRESHOLD)},
)
