"""KB 11: `p OR q` becomes a UNION of the two branches."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT id FROM product WHERE price < ? OR stock = 0 ORDER BY id",
        (params["threshold"],),
    ).fetchall()
    return [row[0] for row in rows]


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int]:
    rows = conn.execute(
        "SELECT id FROM product WHERE price < ? UNION SELECT id FROM product WHERE stock = 0 ORDER BY id",
        (params["threshold"],),
    ).fetchall()
    return [row[0] for row in rows]
