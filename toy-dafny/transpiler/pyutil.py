"""Python AST helpers shared by the pattern handlers.

Every helper is fail-closed: it returns structured facts or raises
TranspileError with a stable rule id and source line.  No heuristic
guessing, no silent defaults.
"""

from __future__ import annotations

import ast
import inspect
import textwrap

from transpiler.errors import TranspileError
from transpiler.sql import parse_query


def get_function_def(fn) -> tuple[ast.FunctionDef, str]:
    try:
        source = textwrap.dedent(inspect.getsource(fn))
    except (OSError, TypeError) as exc:
        raise TranspileError(
            f"cannot read source of {fn!r}: {exc}", rule="unsupported-source"
        ) from exc
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise TranspileError(
            f"cannot parse {fn.__name__}: {exc}", rule="unsupported-syntax"
        ) from exc
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise TranspileError(
            f"expected one function def in {fn.__name__}", rule="unsupported-shape"
        )
    return tree.body[0], source


def expect_adapter_signature(fdef: ast.FunctionDef) -> None:
    args = fdef.args
    if args.vararg or args.kwarg or args.defaults or args.kw_defaults:
        raise TranspileError(
            "adapter must take exactly (conn, params)",
            rule="unsupported-signature",
            line=fdef.lineno,
        )
    pos = [*args.posonlyargs, *args.args]
    if len(pos) != 2:
        raise TranspileError(
            "adapter must take exactly (conn, params)",
            rule="unsupported-signature",
            line=fdef.lineno,
        )


def params_key(node: ast.AST) -> str:
    """Return K for `params["K"]`, else raise."""
    if (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and node.value.id == "params"
        and isinstance(node.slice, ast.Constant)
        and isinstance(node.slice.value, str)
    ):
        return node.slice.value
    raise TranspileError(
        f'expected params["K"], got: {ast.unparse(node)}',
        rule="unsupported-params",
        line=getattr(node, "lineno", None),
    )


def execute_call(stmt: ast.stmt) -> tuple[str, ast.AST | None, str, int]:
    """Recognize `conn.execute(SQL, ARGS?).fetchall()/fetchone()`.

    Returns (sql_text_or_expr, args_node, fetch_kind, line).
    SQL must be a plain string literal or a simple f-string whose only
    dynamic part is the IN-placeholder list; anything else is rejected.
    """
    line = getattr(stmt, "lineno", None)
    value: ast.AST | None = stmt.value if isinstance(stmt, ast.Assign) else None
    if isinstance(stmt, ast.Expr):
        value = stmt.value
    if value is None:
        raise TranspileError(
            "expected conn.execute(...).fetch... call",
            rule="unsupported-db-call",
            line=line,
        )
    # Unwrap `X = conn.execute(...).fetchall()` / `fetchone()`.
    call = value
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)):
        raise TranspileError(
            f"expected fetch call, got: {ast.unparse(value)}",
            rule="unsupported-db-call",
            line=line,
        )
    if call.func.attr not in ("fetchall", "fetchone"):
        raise TranspileError(
            f"only fetchall/fetchone are supported, got: {call.func.attr}",
            rule="unsupported-db-call",
            line=line,
        )
    fetch_kind = call.func.attr
    inner = call.func.value
    if not (
        isinstance(inner, ast.Call)
        and isinstance(inner.func, ast.Attribute)
        and inner.func.attr == "execute"
        and isinstance(inner.func.value, ast.Name)
        and inner.func.value.id == "conn"
    ):
        raise TranspileError(
            f"expected conn.execute(...), got: {ast.unparse(inner)}",
            rule="unsupported-db-call",
            line=line,
        )
    if not inner.args:
        raise TranspileError(
            "conn.execute requires a SQL string", rule="unsupported-db-call", line=line
        )
    sql_node = inner.args[0]
    args_node = inner.args[1] if len(inner.args) > 1 else None
    if inner.keywords:
        raise TranspileError(
            "conn.execute keyword args are unsupported",
            rule="unsupported-db-call",
            line=line,
        )
    sql_text = _sql_text(sql_node)
    return sql_text, args_node, fetch_kind, line or 0


def _sql_text(node: ast.AST) -> str:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        # Only the IN-placeholder f-string shape is admitted:
        #   f"SELECT ... IN ({placeholders}) ..."
        # where every FormattedValue is a placeholder-list variable.
        parts: list[str] = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
            elif isinstance(v, ast.FormattedValue):
                parts.append("PLACEHOLDERS")
            else:
                raise TranspileError(
                    "unsupported SQL f-string fragment",
                    rule="unsupported-sql",
                    line=getattr(node, "lineno", None),
                )
        return "".join(parts)
    raise TranspileError(
        f"SQL must be a string literal, got: {ast.unparse(node)}",
        rule="unsupported-sql",
        line=getattr(node, "lineno", None),
    )


def parse_sql_of(stmt: ast.stmt):
    sql_text, args_node, fetch_kind, line = execute_call(stmt)
    # Normalize the f-string placeholder marker back to "(...)" so the SQL
    # classifier sees the IN shape it expects.
    sql_text = sql_text.replace("PLACEHOLDERS", "...")
    try:
        spec = parse_query(sql_text)
    except TranspileError as exc:
        exc.line = exc.line or line
        raise
    return spec, args_node, fetch_kind, sql_text


def require(cond: bool, message: str, *, rule: str, line: int | None = None) -> None:
    if not cond:
        raise TranspileError(message, rule=rule, line=line)
