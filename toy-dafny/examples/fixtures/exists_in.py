"""Test fixture and Dafny configuration for exists_in."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.exists_in import fn_x, fn_y

SCHEMA = "\nCREATE TABLE customer (\n    id INTEGER PRIMARY KEY,\n    name TEXT NOT NULL\n);\nCREATE TABLE orders (\n    id INTEGER PRIMARY KEY,\n    customer_id INTEGER NOT NULL,\n    amount INTEGER NOT NULL\n);\n"


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO customer (id, name) VALUES (?, ?)", rows["customers"])
    conn.executemany(
        "INSERT INTO orders (id, customer_id, amount) VALUES (?, ?, ?)", rows["orders"]
    )
    conn.commit()


EXAMPLE = Example(
    name="exists_in",
    kb_id=9,
    kb_name="EXISTS_AND_IN_REWRITE",
    template_name="exists_in",
    observation="ordered customer ids that have at least one order",
    sql_contract="SELECT c.id FROM customer c WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) ORDER BY c.id",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"outer": "set<Outer>", "inner": "set<Inner>"},
    dafny_return_type="set<Outer>",
    dafny_helpers={"fn_in": "FnIn", "fn_exists": "FnExists"},
    source_path=Path(__file__).resolve().parents[1] / "exists_in.py",
    cases=(
        Case("no_orders", {"customers": [(1, "ann"), (2, "bob")], "orders": []}, {}),
        Case(
            "some_customers_have_orders",
            {
                "customers": [(1, "ann"), (2, "bob"), (3, "cy")],
                "orders": [(10, 1, 100), (11, 3, 300)],
            },
            {},
        ),
        Case(
            "duplicate_order_membership",
            {
                "customers": [(1, "ann"), (2, "bob")],
                "orders": [(10, 1, 100), (11, 1, 200), (12, 1, 300)],
            },
            {},
        ),
        Case(
            "orders_for_missing_customers",
            {"customers": [(1, "ann")], "orders": [(10, 2, 200), (11, 1, 100)]},
            {},
        ),
        Case(
            "all_customers_have_orders",
            {
                "customers": [(1, "ann"), (2, "bob")],
                "orders": [(10, 1, 100), (11, 2, 200)],
            },
            {},
        ),
    ),
)
