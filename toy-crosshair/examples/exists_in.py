"""KB 9: IN (subquery) becomes EXISTS / semi-join."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT id FROM customer WHERE id IN (SELECT customer_id FROM orders) ORDER BY id"
    ).fetchall()
    return [row[0] for row in rows]


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT c.id FROM customer c WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) ORDER BY c.id"
    ).fetchall()
    return [row[0] for row in rows]
