"""Deliberately incorrect SQLite adapter candidates for negative proof tests."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Mapping

from examples.base import Example
from examples.fixtures.n_plus_one import EXAMPLE as N_PLUS_ONE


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


@dataclass(frozen=True)
class WrongExample:
    name: str
    example: Example
    description: str
    expected_failure: str


def _wrong(
    name: str,
    fn_y,
    description: str,
    expected_failure: str,
) -> WrongExample:
    example = replace(
        N_PLUS_ONE,
        name=name,
        fn_y=fn_y,
        source_path=Path(__file__),
        transpiler_pattern="n_plus_one",
    )
    return WrongExample(name, example, description, expected_failure)


WRONG_EXAMPLES: tuple[WrongExample, ...] = (
    _wrong(
        "wrong_missing_default",
        fn_y_missing_default,
        "Missing parents are indexed instead of defaulting to [].",
        "Dafny rejects the map lookup because a requested parent may be missing.",
    ),
    _wrong(
        "wrong_drop_empty_groups",
        fn_y_drop_empty_groups,
        "Only groups that exist are returned; empty/missing groups are dropped.",
        "Dafny rejects the result because the candidate omits requested parents.",
    ),
    _wrong(
        "wrong_no_empty_guard",
        fn_y_no_empty_guard,
        "The empty-id guard is removed before calling the batched Fetch.",
        "Dafny rejects the call because Fetch requires a non-empty key list.",
    ),
)

WRONG_BY_NAME = {wrong.name: wrong for wrong in WRONG_EXAMPLES}


def get_wrong(name: str) -> WrongExample:
    try:
        return WRONG_BY_NAME[name]
    except KeyError as exc:
        raise KeyError(f"unknown wrong example: {name}") from exc
