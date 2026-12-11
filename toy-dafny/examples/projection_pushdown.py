"""KB 6: an application projection is pushed below the filter."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[tuple[int, str]]:
    rows = conn.execute(
        "SELECT id, name, salary, secret FROM employee ORDER BY id"
    ).fetchall()
    return [(row[0], row[1]) for row in rows if row[0] > params["threshold"]]


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[tuple[int, str]]:
    rows = conn.execute(
        "SELECT id, name FROM employee WHERE id > ? ORDER BY id", (params["threshold"],)
    ).fetchall()
    return [(row[0], row[1]) for row in rows]
