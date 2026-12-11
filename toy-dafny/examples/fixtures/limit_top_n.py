"""Test fixture and Dafny configuration for limit_top_n."""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Mapping
from examples.base import Case, Example
from examples.limit_top_n import fn_x, fn_y

SCHEMA = "\nCREATE TABLE score (\n    id INTEGER PRIMARY KEY,\n    points INTEGER NOT NULL\n);\n"


def seed(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO score (id, points) VALUES (?, ?)", rows)
    conn.commit()


EXAMPLE = Example(
    name="limit_top_n",
    kb_id=20,
    kb_name="LIMIT_AND_TOP_N_PUSHDOWN",
    template_name="limit_top_n",
    observation="ordered ids of the top-N scores, ordered by points desc then id",
    sql_contract="SELECT id FROM score ORDER BY points DESC, id LIMIT ?",
    schema=SCHEMA,
    seed=seed,
    fn_x=fn_x,
    fn_y=fn_y,
    dafny_param_types={"rows": "seq<Row>", "n": "nat"},
    dafny_return_type="seq<int>",
    dafny_helpers={
        "map_seq": "MapSeq",
        "take": "Take",
        "sort_rows": "SortRows",
        "id_of": "IdOf",
    },
    source_path=Path(__file__).resolve().parents[1] / "limit_top_n.py",
    cases=(
        Case("empty_table", [], {"limit": 3}),
        Case("limit_zero", [(1, 10), (2, 20)], {"limit": 0}),
        Case("limit_less_than_rows", [(1, 10), (2, 30), (3, 20)], {"limit": 2}),
        Case("limit_exceeds_rows", [(1, 10), (2, 30)], {"limit": 5}),
        Case("tie_break_by_id", [(2, 100), (1, 100), (3, 50)], {"limit": 3}),
    ),
)
