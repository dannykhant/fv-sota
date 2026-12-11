"""Test fixture and Dafny configuration for or_to_union."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.or_to_union import fn_x, fn_y

SCHEMA = "\nCREATE TABLE product (\n    id INTEGER PRIMARY KEY,\n    price INTEGER NOT NULL,\n    stock INTEGER NOT NULL\n);\n"
THRESHOLD = 10


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO product (id, price, stock) VALUES (?, ?, ?)", rows)
    conn.commit()


EXAMPLE = Example(
    name="or_to_union",
    kb_id=11,
    kb_name="OR_TO_UNION",
    template_name="or_to_union",
    observation="ordered product ids satisfying price < threshold OR stock = 0",
    sql_contract="SELECT id FROM product WHERE price < ? UNION SELECT id FROM product WHERE stock = 0 ORDER BY id",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"rows": "set<Row>"},
    dafny_return_type="set<Row>",
    dafny_helpers={"or_filter": "OrFilter", "union_set": "UnionSet"},
    source_path=Path(__file__).resolve().parents[1] / "or_to_union.py",
    cases=(
        Case("empty_table", [], {"threshold": THRESHOLD}),
        Case(
            "branches_overlap",
            [(1, 5, 3), (2, 50, 0), (3, 5, 0), (4, 50, 3)],
            {"threshold": THRESHOLD},
        ),
        Case(
            "only_price_branch",
            [(1, 5, 3), (2, 7, 3), (3, 50, 3)],
            {"threshold": THRESHOLD},
        ),
        Case(
            "only_stock_branch",
            [(1, 50, 0), (2, 60, 0), (3, 70, 3)],
            {"threshold": THRESHOLD},
        ),
        Case(
            "threshold_boundary",
            [(1, 9, 3), (2, 10, 3), (3, 11, 3)],
            {"threshold": THRESHOLD},
        ),
    ),
    dafny_vars={"threshold": str(THRESHOLD)},
)
