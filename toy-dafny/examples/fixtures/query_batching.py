"""Test fixture and Dafny configuration for query_batching."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.query_batching import fn_x, fn_y

SCHEMA = "\nCREATE TABLE account (\n    id INTEGER PRIMARY KEY,\n    value INTEGER NOT NULL\n);\n"


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO account (id, value) VALUES (?, ?)", rows)
    conn.commit()


EXAMPLE = Example(
    name="query_batching",
    kb_id=3,
    kb_name="QUERY_BATCHING",
    template_name="query_batching",
    observation="ordered scalar value per requested id; None for a missing id",
    sql_contract="SELECT id, value FROM account WHERE id IN (...) ORDER BY id",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"rows": "seq<Row>", "ids": "seq<int>"},
    dafny_return_type="seq<Opt>",
    dafny_helpers={
        "lookup": "Lookup",
        "fetch": "Fetch",
        "build_map": "BuildMap",
        "lookup_all": "LookupAll",
    },
    source_path=Path(__file__).resolve().parents[1] / "query_batching.py",
    cases=(
        Case("empty_inputs", [], {"ids": []}),
        Case("all_present", [(1, 100), (2, 200), (3, 300)], {"ids": [1, 2, 3]}),
        Case("missing_ids", [(1, 100), (3, 300)], {"ids": [1, 2, 3]}),
        Case("ids_order_differs", [(1, 100), (2, 200), (3, 300)], {"ids": [3, 1, 2]}),
        Case("duplicate_requested_ids", [(1, 100), (2, 200)], {"ids": [2, 2, 1]}),
        Case("rows_outside_requested_ids", [(1, 100), (9, 900)], {"ids": [1, 2]}),
    ),
)
