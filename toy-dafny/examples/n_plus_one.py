"""KB 2: N+1 -> one batched IN query, ordered child lists per parent."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[list[int]]:
    result: list[list[int]] = []
    for parent_id in params["parent_ids"]:
        rows = conn.execute(
            "SELECT id FROM child WHERE parent_id = ? ORDER BY id", (parent_id,)
        ).fetchall()
        result.append([row[0] for row in rows])
    return result


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[list[int]]:
    parent_ids = params["parent_ids"]
    if not parent_ids:
        return []
    placeholders = ",".join(("?" for _ in parent_ids))
    rows = conn.execute(
        f"SELECT parent_id, id FROM child WHERE parent_id IN ({placeholders}) ORDER BY parent_id, id",
        tuple(parent_ids),
    ).fetchall()
    by_parent: dict[int, list[int]] = {}
    for parent_id, child_id in rows:
        by_parent.setdefault(parent_id, []).append(child_id)
    return [by_parent.get(parent_id, []) for parent_id in parent_ids]
