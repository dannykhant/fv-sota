"""Test fixture and Dafny configuration for application_aggregation."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.application_aggregation import fn_x, fn_y

SCHEMA = "\nCREATE TABLE orders (\n    id INTEGER PRIMARY KEY,\n    amount INTEGER NOT NULL,\n    status TEXT NOT NULL\n);\n"


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO orders (id, amount, status) VALUES (?, ?, ?)", rows)
    conn.commit()


EXAMPLE = Example(
    name="application_aggregation",
    kb_id=22,
    kb_name="APPLICATION_SIDE_AGGREGATION_TO_SQL",
    template_name="application_aggregation",
    observation="integer sum of paid order amounts; 0 for an empty set",
    sql_contract="SELECT COALESCE(SUM(amount), 0) FROM orders WHERE status = 'paid'",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"rows": "seq<Row>"},
    dafny_return_type="int",
    dafny_helpers={"app_sum": "AppSum", "sql_sum": "SqlSum"},
    source_path=Path(__file__).resolve().parents[1] / "application_aggregation.py",
    cases=(
        Case("empty_table", [], {}),
        Case("only_paid", [(1, 10, "paid"), (2, 20, "paid")], {}),
        Case(
            "mixed_statuses",
            [(1, 10, "paid"), (2, 20, "open"), (3, 30, "paid"), (4, 40, "cancelled")],
            {},
        ),
        Case("no_paid", [(1, 10, "open"), (2, 20, "cancelled")], {}),
        Case(
            "negative_amounts", [(1, 10, "paid"), (2, -3, "paid"), (3, -7, "paid")], {}
        ),
    ),
)
