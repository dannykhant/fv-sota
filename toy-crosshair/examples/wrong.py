"""Copied deliberately incorrect candidates for the N+1 example."""

from __future__ import annotations

import sqlite3
from typing import Any, Mapping


def fn_y_missing_default(
    conn: sqlite3.Connection, params: Mapping[str, Any]
) -> list[list[int]]:
    parent_ids = params["parent_ids"]
    if not parent_ids:
        return []
    placeholders = ",".join("?" for _ in parent_ids)
    rows = conn.execute(
        f"SELECT parent_id, id FROM child WHERE parent_id IN ({placeholders}) "
        "ORDER BY parent_id, id",
        tuple(parent_ids),
    ).fetchall()
    by_parent: dict[int, list[int]] = {}
    for parent_id, child_id in rows:
        by_parent.setdefault(parent_id, []).append(child_id)
    return [by_parent[parent_id] for parent_id in parent_ids]


def fn_y_drop_empty_groups(
    conn: sqlite3.Connection, params: Mapping[str, Any]
) -> list[list[int]]:
    parent_ids = params["parent_ids"]
    if not parent_ids:
        return []
    placeholders = ",".join("?" for _ in parent_ids)
    rows = conn.execute(
        f"SELECT parent_id, id FROM child WHERE parent_id IN ({placeholders}) "
        "ORDER BY parent_id, id",
        tuple(parent_ids),
    ).fetchall()
    by_parent: dict[int, list[int]] = {}
    for parent_id, child_id in rows:
        by_parent.setdefault(parent_id, []).append(child_id)
    return [by_parent[parent_id] for parent_id in parent_ids if parent_id in by_parent]


def fn_y_no_empty_guard(
    conn: sqlite3.Connection, params: Mapping[str, Any]
) -> list[list[int]]:
    parent_ids = params["parent_ids"]
    placeholders = ",".join("?" for _ in parent_ids)
    rows = conn.execute(
        f"SELECT parent_id, id FROM child WHERE parent_id IN ({placeholders}) "
        "ORDER BY parent_id, id",
        tuple(parent_ids),
    ).fetchall()
    by_parent: dict[int, list[int]] = {}
    for parent_id, child_id in rows:
        by_parent.setdefault(parent_id, []).append(child_id)
    return [by_parent.get(parent_id, []) for parent_id in parent_ids]


WRONG_ADAPTERS = {
    "wrong_missing_default": fn_y_missing_default,
    "wrong_drop_empty_groups": fn_y_drop_empty_groups,
    "wrong_no_empty_guard": fn_y_no_empty_guard,
}
