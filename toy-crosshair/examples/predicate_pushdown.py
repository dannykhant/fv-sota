"""KB 5: application-side filtering is pushed into the SQL predicate."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute("SELECT id, price, active FROM item ORDER BY id").fetchall()
    return [row[0] for row in rows if row[1] > params["threshold"] and row[2] == 1]


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT id FROM item WHERE price > ? AND active = 1 ORDER BY id",
        (params["threshold"],),
    ).fetchall()
    return [row[0] for row in rows]
