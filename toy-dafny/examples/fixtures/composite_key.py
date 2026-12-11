"""Test fixture and Dafny configuration for composite_key."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.composite_key import fn_x, fn_y

SCHEMA = "\nCREATE TABLE child (\n    a INTEGER NOT NULL,\n    b INTEGER NOT NULL,\n    value INTEGER NOT NULL\n);\nCREATE INDEX child_ab ON child(a, b);\n"


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO child (a, b, value) VALUES (?, ?, ?)", rows)
    conn.commit()


EXAMPLE = Example(
    name="composite_key_batch_lookup",
    kb_id=31,
    kb_name="COMPOSITE_KEY_BATCH_LOOKUP",
    template_name="composite_key_batch_lookup",
    observation="ordered value lists per requested composite key; [] for a missing key",
    sql_contract="SELECT a, b, value FROM child WHERE (a, b) IN (VALUES (?, ?), ...) ORDER BY a, b, value",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"rows": "seq<Row>", "keys": "seq<Key>"},
    dafny_return_type="seq<seq<int>>",
    dafny_helpers={
        "values_of": "ValuesOf",
        "fetch": "Fetch",
        "build_map": "BuildMap",
        "lookup_all": "LookupAll",
    },
    source_path=Path(__file__).resolve().parents[1] / "composite_key.py",
    cases=(
        Case("empty_inputs", [], {"pairs": []}),
        Case(
            "single_pair_multiple_values",
            [(1, 2, 10), (1, 2, 11), (3, 4, 40)],
            {"pairs": [(1, 2)]},
        ),
        Case(
            "multiple_pairs_with_missing",
            [(1, 2, 10), (1, 2, 11), (3, 4, 40)],
            {"pairs": [(1, 2), (3, 4), (9, 9)]},
        ),
        Case(
            "pair_order_differs",
            [(1, 2, 10), (3, 4, 40), (5, 6, 60)],
            {"pairs": [(5, 6), (1, 2)]},
        ),
        Case(
            "duplicate_requested_pairs",
            [(1, 2, 10), (3, 4, 40)],
            {"pairs": [(1, 2), (1, 2), (9, 9)]},
        ),
    ),
)
