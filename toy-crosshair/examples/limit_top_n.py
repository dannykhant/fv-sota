"""KB 20: application slicing / projection becomes SQL Top-N."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT id, points FROM score ORDER BY points DESC, id"
    ).fetchall()
    limit = params["limit"]
    return [row[0] for row in rows[:limit]]


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT id FROM score ORDER BY points DESC, id LIMIT ?", (params["limit"],)
    ).fetchall()
    return [row[0] for row in rows]
