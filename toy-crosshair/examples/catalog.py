"""SQLite schemas and seeders for the copied adapter examples."""

from __future__ import annotations

import sqlite3
from typing import Any

from examples.application_aggregation import fn_x as aggregation_x
from examples.application_aggregation import fn_y as aggregation_y
from examples.base import Example
from examples.composite_key import fn_x as composite_x
from examples.composite_key import fn_y as composite_y
from examples.exists_in import fn_x as exists_x
from examples.exists_in import fn_y as exists_y
from examples.limit_top_n import fn_x as limit_x
from examples.limit_top_n import fn_y as limit_y
from examples.n_plus_one import fn_x as n_plus_one_x
from examples.n_plus_one import fn_y as n_plus_one_y
from examples.not_in_anti_join import fn_x as not_in_x
from examples.not_in_anti_join import fn_y as not_in_y
from examples.or_to_union import fn_x as union_x
from examples.or_to_union import fn_y as union_y
from examples.predicate_pushdown import fn_x as predicate_x
from examples.predicate_pushdown import fn_y as predicate_y
from examples.projection_pushdown import fn_x as projection_x
from examples.projection_pushdown import fn_y as projection_y
from examples.query_batching import fn_x as batching_x
from examples.query_batching import fn_y as batching_y


def _seed_child(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO child (parent_id, id) VALUES (?, ?)", rows)


def _seed_accounts(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO account (id, value) VALUES (?, ?)", rows)


def _seed_items(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO item (id, price, active) VALUES (?, ?, ?)", rows)


def _seed_employees(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany(
        "INSERT INTO employee (id, name, salary, secret) VALUES (?, ?, ?, ?)", rows
    )


def _seed_orders(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany(
        "INSERT INTO orders (id, amount, status) VALUES (?, ?, ?)", rows
    )


def _seed_customer_orders(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO customer (id, name) VALUES (?, ?)", rows["customers"])
    conn.executemany(
        "INSERT INTO orders (id, customer_id, amount) VALUES (?, ?, ?)", rows["orders"]
    )


def _seed_customers_blocked(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO customer (id) VALUES (?)", rows["customers"])
    conn.executemany(
        "INSERT INTO blocked (customer_id) VALUES (?)", rows["blocked"]
    )


def _seed_products(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO product (id, price, stock) VALUES (?, ?, ?)", rows)


def _seed_scores(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO score (id, points) VALUES (?, ?)", rows)


def _seed_composite_child(conn: sqlite3.Connection, rows: Any) -> None:
    conn.executemany("INSERT INTO child (a, b, value) VALUES (?, ?, ?)", rows)


EXAMPLES = (
    Example(
        "n_plus_one",
        """
        CREATE TABLE child (id INTEGER PRIMARY KEY, parent_id INTEGER NOT NULL);
        CREATE INDEX child_parent_id ON child(parent_id);
        """,
        _seed_child,
        n_plus_one_x,
        n_plus_one_y,
    ),
    Example(
        "query_batching",
        """
        CREATE TABLE account (id INTEGER PRIMARY KEY, value INTEGER NOT NULL);
        """,
        _seed_accounts,
        batching_x,
        batching_y,
    ),
    Example(
        "predicate_pushdown",
        """
        CREATE TABLE item (
            id INTEGER PRIMARY KEY, price INTEGER NOT NULL, active INTEGER NOT NULL
        );
        """,
        _seed_items,
        predicate_x,
        predicate_y,
    ),
    Example(
        "projection_pushdown",
        """
        CREATE TABLE employee (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            salary INTEGER NOT NULL,
            secret TEXT NOT NULL
        );
        """,
        _seed_employees,
        projection_x,
        projection_y,
    ),
    Example(
        "application_aggregation",
        """
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY, amount INTEGER NOT NULL, status TEXT NOT NULL
        );
        """,
        _seed_orders,
        aggregation_x,
        aggregation_y,
    ),
    Example(
        "exists_in",
        """
        CREATE TABLE customer (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, amount INTEGER NOT NULL
        );
        """,
        _seed_customer_orders,
        exists_x,
        exists_y,
    ),
    Example(
        "not_in_anti_join",
        """
        CREATE TABLE customer (id INTEGER PRIMARY KEY);
        CREATE TABLE blocked (customer_id INTEGER);
        """,
        _seed_customers_blocked,
        not_in_x,
        not_in_y,
    ),
    Example(
        "or_to_union",
        """
        CREATE TABLE product (
            id INTEGER PRIMARY KEY, price INTEGER NOT NULL, stock INTEGER NOT NULL
        );
        """,
        _seed_products,
        union_x,
        union_y,
    ),
    Example(
        "limit_top_n",
        """
        CREATE TABLE score (id INTEGER PRIMARY KEY, points INTEGER NOT NULL);
        """,
        _seed_scores,
        limit_x,
        limit_y,
    ),
    Example(
        "composite_key_batch_lookup",
        """
        CREATE TABLE child (a INTEGER NOT NULL, b INTEGER NOT NULL, value INTEGER NOT NULL);
        CREATE INDEX child_ab ON child(a, b);
        """,
        _seed_composite_child,
        composite_x,
        composite_y,
    ),
)

BY_NAME = {example.name: example for example in EXAMPLES}


def get(name: str) -> Example:
    try:
        return BY_NAME[name]
    except KeyError as exc:
        raise KeyError(f"unknown example: {name}") from exc
