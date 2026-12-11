"""Test fixture and Dafny configuration for not_in_anti_join."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.not_in_anti_join import fn_x, fn_y

SCHEMA = "\nCREATE TABLE customer (\n    id INTEGER PRIMARY KEY\n);\nCREATE TABLE blocked (\n    customer_id INTEGER\n);\n"


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO customer (id) VALUES (?)", rows["customers"])
    conn.executemany("INSERT INTO blocked (customer_id) VALUES (?)", rows["blocked"])
    conn.commit()


EXAMPLE = Example(
    name="not_in_anti_join",
    kb_id=10,
    kb_name="NOT_IN_TO_ANTI_JOIN",
    template_name="not_in_anti_join",
    observation="ordered non-blocked customer ids",
    sql_contract="SELECT c.id FROM customer c WHERE NOT EXISTS (SELECT 1 FROM blocked b WHERE b.customer_id = c.id) ORDER BY c.id",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"outer": "set<Outer>", "inner": "set<Inner>"},
    dafny_return_type="set<Outer>",
    dafny_helpers={"fn_not_in": "NotInSet", "fn_not_exists": "NotExistsSet"},
    source_path=Path(__file__).resolve().parents[1] / "not_in_anti_join.py",
    cases=(
        Case("empty_blocked", {"customers": [(1,), (2,), (3,)], "blocked": []}, {}),
        Case(
            "some_blocked",
            {"customers": [(1,), (2,), (3,), (4,)], "blocked": [(2,), (4,)]},
            {},
        ),
        Case("all_blocked", {"customers": [(1,), (2,)], "blocked": [(1,), (2,)]}, {}),
        Case(
            "blocked_ids_without_customers",
            {"customers": [(1,), (2,)], "blocked": [(3,), (4,)]},
            {},
        ),
        Case(
            "duplicate_blocked_ids",
            {"customers": [(1,), (2,), (3,)], "blocked": [(2,), (2,), (3,)]},
            {},
        ),
    ),
    negative_cases=(
        Case(
            "null_in_blocked_is_unsafe",
            {"customers": [(1,), (2,)], "blocked": [(None,)]},
            {},
            note="NOT IN (NULL) is UNKNOWN; NOT EXISTS is true",
            expect_divergence=True,
        ),
    ),
)
