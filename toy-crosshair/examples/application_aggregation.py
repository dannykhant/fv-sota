"""KB 7/22: application sum over paid orders becomes SQL SUM."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> int:
    rows = conn.execute("SELECT amount, status FROM orders ORDER BY id").fetchall()
    return sum((row[0] for row in rows if row[1] == "paid"))


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> int:
    row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM orders WHERE status = 'paid'"
    ).fetchone()
    return int(row[0])
