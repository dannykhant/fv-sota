"""Minimal SQLite example definition for CrossHair comparisons."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any, Callable, Mapping


@dataclass(frozen=True)
class Example:
    name: str
    schema: str
    seed: Callable[[sqlite3.Connection, Any], None]
    fn_x: Callable[[sqlite3.Connection, Mapping[str, Any]], Any]
    fn_y: Callable[[sqlite3.Connection, Mapping[str, Any]], Any]
