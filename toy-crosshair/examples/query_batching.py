"""KB 3: many point lookups become one batched IN lookup.

The observable result is the scalar value for each requested id, or None when
the id is missing. The SQLite primary key makes the lookup unique."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int | None]:
    result: list[int | None] = []
    for account_id in params["ids"]:
        row = conn.execute(
            "SELECT value FROM account WHERE id = ?", (account_id,)
        ).fetchone()
        result.append(None if row is None else row[0])
    return result


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[int | None]:
    ids = params["ids"]
    if not ids:
        return []
    placeholders = ",".join(("?" for _ in ids))
    rows = conn.execute(
        f"SELECT id, value FROM account WHERE id IN ({placeholders}) ORDER BY id",
        tuple(ids),
    ).fetchall()
    by_id: dict[int, int] = {}
    for account_id, value in rows:
        by_id.setdefault(account_id, value)
    return [by_id.get(account_id) for account_id in ids]
