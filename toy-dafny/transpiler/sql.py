"""Minimal SQL shape parser for the 10 supported adapter patterns.

This is not a general SQL parser.  It normalizes whitespace, splits UNION
branches, extracts the SELECT list / FROM table / WHERE / ORDER BY / LIMIT
fragments, and classifies the WHERE clause into the small set of shapes the
transpiler supports.  Anything else raises :class:`TranspileError`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from transpiler.errors import TranspileError


def _norm(sql: str) -> str:
    return re.sub(r"\s+", " ", sql.strip())


def _norm_upper(sql: str) -> str:
    return _norm(sql).upper()


@dataclass(frozen=True)
class SqlSpec:
    raw: str
    kind: str  # "select" | "union"
    columns: tuple[str, ...]
    table: str
    alias: str | None
    where: str
    where_kind: str
    order_by: str
    limit_placeholder: bool
    branches: tuple["SqlSpec", ...] = ()
    extra: dict = field(default_factory=dict, compare=False)


def _split_union(sql: str) -> list[str]:
    # UNION appears only at top level in our examples; a paren-depth split
    # is enough and stays fail-closed for anything nested/unexpected.
    parts: list[str] = []
    depth = 0
    current: list[str] = []
    upper = sql.upper()
    i = 0
    in_str = False
    while i < len(sql):
        c = sql[i]
        if c == "'" and (i == 0 or sql[i - 1] != "'"):
            in_str = not in_str
            current.append(c)
            i += 1
            continue
        if not in_str:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            if (
                depth == 0
                and upper.startswith("UNION", i)
                and (
                    (i == 0 or not sql[i - 1].isalnum() and sql[i - 1] != "_")
                    and (
                        i + 5 >= len(sql)
                        or not sql[i + 5].isalnum()
                        and sql[i + 5] != "_"
                    )
                )
            ):
                parts.append("".join(current))
                current = []
                i += 5
                continue
        current.append(c)
        i += 1
    parts.append("".join(current))
    return [p for p in (_norm(p) for p in parts) if p]


def _classify_where(where: str) -> str:
    w = _norm_upper(where)
    if not w:
        return "none"
    if re.fullmatch(r"ID\s+IN\s*\(SELECT\s+CUSTOMER_ID\s+FROM\s+ORDERS\)", w):
        return "in-subquery-orders"
    if re.fullmatch(
        r"EXISTS\s*\(SELECT\s+1\s+FROM\s+ORDERS\s+O\s+WHERE\s+O\.CUSTOMER_ID\s*=\s*C\.ID\)",
        w,
    ):
        return "exists-orders"
    if re.fullmatch(r"ID\s+NOT\s+IN\s*\(SELECT\s+CUSTOMER_ID\s+FROM\s+BLOCKED\)", w):
        return "not-in-subquery-blocked"
    if re.fullmatch(
        r"NOT\s+EXISTS\s*\(SELECT\s+1\s+FROM\s+BLOCKED\s+B\s+WHERE\s+B\.CUSTOMER_ID\s*=\s*C\.ID\)",
        w,
    ):
        return "not-exists-blocked"
    if re.fullmatch(r"PARENT_ID\s*=\s*\?", w):
        return "point-eq-parent"
    if re.fullmatch(r"ID\s*=\s*\?", w):
        return "point-eq-id"
    if re.fullmatch(r"A\s*=\s*\?\s*AND\s*B\s*=\s*\?", w):
        return "point-eq-composite"
    if re.search(r"WHERE\s+.*", w):
        pass
    if re.fullmatch(r"PARENT_ID\s+IN\s*\(.*\)", w):
        return "in-parent"
    if re.fullmatch(r"ID\s+IN\s*\(.*\)", w):
        return "in-id"
    if re.fullmatch(r"\(A\s*,\s*B\)\s+IN\s*\(VALUES\s*.*\)", w):
        return "in-composite-values"
    if re.fullmatch(r"PRICE\s*>\s*\?\s*AND\s*ACTIVE\s*=\s*1", w):
        return "pred-price-active"
    if re.fullmatch(r"ID\s*>\s*\?", w):
        return "gt-id"
    if re.fullmatch(r"PRICE\s*<\s*\?\s*OR\s*STOCK\s*=\s*0", w):
        return "or-price-stock"
    if re.fullmatch(r"PRICE\s*<\s*\?", w):
        return "lt-price"
    if re.fullmatch(r"STOCK\s*=\s*0", w):
        return "eq-stock-zero"
    if re.fullmatch(r"STATUS\s*=\s*'PAID'", w):
        return "eq-status-paid"
    return "unknown"


def parse_select(sql: str) -> SqlSpec:
    """Parse one supported SELECT statement; UNION is handled by parse_query."""
    text = _norm(sql)
    upper = text.upper()
    if not upper.startswith("SELECT "):
        raise TranspileError(
            f"only SELECT is supported, got: {sql!r}", rule="unsupported-sql"
        )
    # Split ORDER BY / LIMIT off the end (top-level only for our shapes).
    order_by = ""
    m_order = re.search(r"\sORDER\s+BY\s+(.+)$", text, re.IGNORECASE)
    remainder = text
    if m_order:
        order_by = _norm(m_order.group(1))
        # LIMIT may trail ORDER BY.
        m_lim = re.search(r"\sLIMIT\s+\?\s*$", order_by, re.IGNORECASE)
        limit_placeholder = bool(m_lim)
        if m_lim:
            order_by = _norm(order_by[: m_lim.start()])
        remainder = text[: m_order.start()]
    else:
        m_lim_only = re.search(r"\sLIMIT\s+\?\s*$", remainder, re.IGNORECASE)
        limit_placeholder = bool(m_lim_only)
        if m_lim_only:
            remainder = remainder[: m_lim_only.start()]
    m = re.match(
        r"SELECT\s+(?P<cols>.+?)\s+FROM\s+(?P<rest>.+)$",
        remainder,
        re.IGNORECASE | re.DOTALL,
    )
    if not m:
        raise TranspileError(
            f"cannot parse SELECT ... FROM: {sql!r}", rule="unsupported-sql"
        )
    cols_raw = _norm(m.group("cols"))
    rest = _norm(m.group("rest"))
    # WHERE split (top-level; EXISTS/SUBQUERY parens are preserved in `where`).
    where = ""
    from_part = rest
    m_where = re.search(r"\sWHERE\s+(.+)$", rest, re.IGNORECASE)
    if m_where:
        from_part = _norm(rest[: m_where.start()])
        where = _norm(m_where.group(1))
    # FROM table + optional alias.
    m_from = re.match(
        r"(?P<table>[A-Za-z_][A-Za-z0-9_]*)(?:\s+(?P<alias>[A-Za-z_][A-Za-z0-9_]*))?$",
        from_part,
    )
    if not m_from:
        raise TranspileError(
            f"unsupported FROM clause: {from_part!r}", rule="unsupported-sql"
        )
    table = m_from.group("table")
    alias = m_from.group("alias")
    # Special aggregate shape: SELECT COALESCE(SUM(amount), 0) ...
    if re.match(r"COALESCE\s*\(\s*SUM\s*\(", cols_raw, re.IGNORECASE):
        columns = (cols_raw,)
    else:
        columns = tuple(_norm(c) for c in cols_raw.split(","))
    where_kind = _classify_where(where)
    if where and where_kind == "unknown":
        raise TranspileError(
            f"unsupported WHERE clause: {where!r}", rule="unsupported-sql-where"
        )
    return SqlSpec(
        raw=text,
        kind="select",
        columns=columns,
        table=table,
        alias=alias,
        where=where,
        where_kind=where_kind,
        order_by=order_by,
        limit_placeholder=limit_placeholder,
    )


def parse_query(sql: str) -> SqlSpec:
    """Parse a supported query, including UNION of two SELECT branches."""
    branches = _split_union(sql)
    if len(branches) == 1:
        return parse_select(branches[0])
    if len(branches) == 2:
        left = parse_select(branches[0])
        right = parse_select(branches[1])
        # Trailing ORDER BY belongs to the whole UNION in our examples; the
        # branch split above leaves it on the right branch.  Hoist it.
        order_by = right.order_by
        right = SqlSpec(
            raw=right.raw,
            kind=right.kind,
            columns=right.columns,
            table=right.table,
            alias=right.alias,
            where=right.where,
            where_kind=right.where_kind,
            order_by="",
            limit_placeholder=right.limit_placeholder,
            branches=right.branches,
            extra=dict(right.extra),
        )
        return SqlSpec(
            raw=_norm(sql),
            kind="union",
            columns=left.columns,
            table=left.table,
            alias=left.alias,
            where="",
            where_kind="union",
            order_by=order_by,
            limit_placeholder=False,
            branches=(left, right),
        )
    raise TranspileError(
        f"only binary UNION is supported, got: {sql!r}", rule="unsupported-sql-union"
    )
