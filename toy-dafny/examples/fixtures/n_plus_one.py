"""Test fixture and Dafny configuration for n_plus_one."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.n_plus_one import fn_x, fn_y

SCHEMA = "\nCREATE TABLE child (\n    id INTEGER PRIMARY KEY,\n    parent_id INTEGER NOT NULL\n);\nCREATE INDEX child_parent_id ON child(parent_id);\n"


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO child (parent_id, id) VALUES (?, ?)", rows)
    conn.commit()


EXAMPLE = Example(
    name="n_plus_one",
    kb_id=2,
    kb_name="N_PLUS_ONE_QUERY_ELIMINATION",
    template_name="n_plus_one",
    observation="ordered child ids per requested parent; [] for a missing parent",
    sql_contract="SELECT parent_id, id FROM child WHERE parent_id IN (...) ORDER BY parent_id, id",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"rows": "seq<Row>", "ids": "seq<int>"},
    dafny_return_type="seq<seq<int>>",
    dafny_helpers={
        "children_of": "ChildrenOf",
        "fetch": "Fetch",
        "build_map": "BuildMap",
        "lookup_all": "LookupAll",
    },
    source_path=Path(__file__).resolve().parents[1] / "n_plus_one.py",
    cases=(
        Case("empty_inputs", [], {"parent_ids": []}),
        Case("single_parent", [(1, 10)], {"parent_ids": [1]}),
        Case(
            "empty_groups_and_missing_parents",
            [(1, 10), (1, 11)],
            {"parent_ids": [1, 2, 3]},
        ),
        Case(
            "ids_order_and_table_order_differ",
            [(2, 20), (1, 10), (1, 11), (1, 12)],
            {"parent_ids": [2, 1]},
        ),
        Case("duplicate_requested_ids", [(1, 10), (1, 11)], {"parent_ids": [1, 1, 2]}),
        Case("rows_outside_requested_ids", [(1, 10), (3, 30)], {"parent_ids": [1, 2]}),
    ),
)
