"""KB 31: per-pair point lookups become one composite-key tuple-IN batch."""

from __future__ import annotations
import sqlite3
from typing import Any, Mapping


def fn_x(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[list[int]]:
    result: list[list[int]] = []
    for a, b in params["pairs"]:
        rows = conn.execute(
            "SELECT value FROM child WHERE a = ? AND b = ? ORDER BY value", (a, b)
        ).fetchall()
        result.append([row[0] for row in rows])
    return result


def fn_y(conn: sqlite3.Connection, params: Mapping[str, Any]) -> list[list[int]]:
    pairs = params["pairs"]
    if not pairs:
        return []
    row_placeholders = ",".join(("(?, ?)" for _ in pairs))
    flat_params = [value for pair in pairs for value in pair]
    rows = conn.execute(
        f"SELECT a, b, value FROM child WHERE (a, b) IN (VALUES {row_placeholders}) ORDER BY a, b, value",
        tuple(flat_params),
    ).fetchall()
    by_pair: dict[tuple[int, int], list[int]] = {}
    for a, b, value in rows:
        by_pair.setdefault((a, b), []).append(value)
    return [by_pair.get(pair, []) for pair in pairs]
