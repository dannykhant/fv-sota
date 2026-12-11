"""KB 10: NOT IN -> NOT EXISTS / anti-join, gated on non-NULL keys.

The safe cases have no NULL keys. The negative case contains a NULL in the
anti-join input: SQLite `NOT IN (NULL)` is UNKNOWN and returns no rows, while
`NOT EXISTS` returns every outer row. The CLI reports that case as an expected
divergence, exercising the safety precondition."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT id FROM customer WHERE id NOT IN (SELECT customer_id FROM blocked) ORDER BY id"
    ).fetchall()
    return [row[0] for row in rows]


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT c.id FROM customer c WHERE NOT EXISTS (SELECT 1 FROM blocked b WHERE b.customer_id = c.id) ORDER BY c.id"
    ).fetchall()
    return [row[0] for row in rows]
