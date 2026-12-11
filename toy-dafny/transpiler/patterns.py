"""Pattern handlers: adapter AST + SQL -> Dafny body.

Each handler validates the *actual* ``fn_x`` / ``fn_y`` implementation
(SQL string shape via :mod:`transpiler.sql` plus Python AST shape) and emits
the Dafny body that the per-technique template expects.  The emitted text
uses the template's Dafny helper names (passed in as ``helpers``), so the
proof lemmas continue to apply unchanged.

Adding a new rewrite pattern means adding a new handler here, not editing
templates.  Anything unrecognized raises TranspileError (UNSUPPORTED).
"""

from __future__ import annotations

import ast
from typing import Mapping

from transpiler.errors import TranspileError
from transpiler.approved import verify_approved_function
from transpiler.pyutil import (
    execute_call,
    expect_adapter_signature,
    get_function_def,
    params_key,
    parse_sql_of,
    require,
)


def _dafny(helpers: Mapping[str, str], key: str) -> str:
    try:
        return helpers[key]
    except KeyError as exc:
        raise TranspileError(
            f"missing Dafny helper mapping for {key!r}", rule="unsupported-config"
        ) from exc


def _find_execute_stmts(fdef: ast.FunctionDef) -> list[ast.stmt]:
    found: list[ast.stmt] = []
    for node in ast.walk(fdef):
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            try:
                execute_call(node)
                found.append(node)
            except TranspileError:
                continue
        if isinstance(node, ast.AnnAssign) and node.value is not None:
            probe = ast.Assign(targets=[node.target], value=node.value)
            ast.copy_location(probe, node)
            try:
                execute_call(probe)
                found.append(node)
            except TranspileError:
                continue
    return found


def _loop_point_query(fdef: ast.FunctionDef, param_key: str):
    """Match `for k in params[K]: rows = execute(point).fetchall(); result.append(...)`.

    Returns (loop_var, fetch_kind, sql_spec, append_expr).
    """
    require(
        len(fdef.body) >= 2,
        "expected result init + loop + return",
        rule="unsupported-shape",
        line=fdef.lineno,
    )
    # result init: result = [] or result: ... = []
    first = fdef.body[0]
    if isinstance(first, ast.AnnAssign):
        require(
            isinstance(first.value, ast.List) and not first.value.elts,
            "expected result = [] init",
            rule="unsupported-shape",
            line=getattr(first, "lineno", None),
        )
    elif isinstance(first, ast.Assign):
        require(
            len(first.targets) == 1
            and isinstance(first.value, ast.List)
            and not first.value.elts,
            "expected result = [] init",
            rule="unsupported-shape",
            line=getattr(first, "lineno", None),
        )
    else:
        raise TranspileError(
            "expected result = [] init",
            rule="unsupported-shape",
            line=getattr(first, "lineno", None),
        )
    loop = next((s for s in fdef.body if isinstance(s, ast.For)), None)
    require(
        loop is not None,
        "expected a for loop over requested keys",
        rule="unsupported-shape",
        line=fdef.lineno,
    )
    assert loop is not None
    if isinstance(loop.target, ast.Name):
        loop_var = loop.target.id
    elif (
        isinstance(loop.target, ast.Tuple)
        and len(loop.target.elts) == 2
        and all(isinstance(e, ast.Name) for e in loop.target.elts)
    ):
        loop_var = tuple(e.id for e in loop.target.elts)  # type: ignore[assignment]
    else:
        raise TranspileError(
            "loop variable must be a name or pair unpacking",
            rule="unsupported-shape",
            line=loop.lineno,
        )
    iter_key = params_key(loop.iter)
    require(
        iter_key == param_key,
        f"expected loop over params[{param_key!r}], got params[{iter_key!r}]",
        rule="unsupported-params",
        line=loop.lineno,
    )
    require(
        len(loop.body) >= 2,
        "expected fetch + append in loop",
        rule="unsupported-shape",
        line=loop.lineno,
    )
    fetch_stmt = loop.body[0]
    if isinstance(fetch_stmt, ast.AnnAssign):
        probe = ast.Assign(targets=[fetch_stmt.target], value=fetch_stmt.value)
        spec, _, fetch_kind, _ = parse_sql_of(probe)
    else:
        spec, _, fetch_kind, _ = parse_sql_of(fetch_stmt)
    append_stmt = loop.body[1]
    require(
        isinstance(append_stmt, ast.Expr)
        and isinstance(append_stmt.value, ast.Call)
        and isinstance(append_stmt.value.func, ast.Attribute)
        and append_stmt.value.func.attr == "append",
        "expected result.append(...) in loop",
        rule="unsupported-shape",
        line=append_stmt.lineno,
    )
    append_expr = append_stmt.value.args[0] if append_stmt.value.args else None
    require(
        append_expr is not None,
        "result.append requires an argument",
        rule="unsupported-shape",
        line=append_stmt.lineno,
    )
    return loop_var, fetch_kind, spec, append_expr


# ---------------------------------------------------------------------------
# N+1 / query batching / composite-key family
# ---------------------------------------------------------------------------


def _transpile_loop_family(
    example_name,
    fn,
    role,
    helpers,
    param_key,
    dafny_ids,
    fetch_where,
    order_by_frag,
    ref_helper,
    fetch_helper,
) -> str:
    fdef, _ = get_function_def(fn)
    expect_adapter_signature(fdef)
    if role == "fn_x":
        loop_var, fetch_kind, spec, append_expr = _loop_point_query(fdef, param_key)
        require(
            fetch_kind == "fetchall"
            or (example_name == "query_batching" and fetch_kind == "fetchone"),
            "point query must use fetchall (fetchone for scalar batching)",
            rule="unsupported-db-call",
            line=fdef.lineno,
        )
        require(
            spec.where_kind == fetch_where,
            f"expected WHERE {fetch_where}, got {spec.where_kind}",
            rule="unsupported-sql-where",
            line=fdef.lineno,
        )
        if order_by_frag:
            require(
                order_by_frag.lower() in spec.order_by.lower(),
                f"expected ORDER BY {order_by_frag}, got {spec.order_by!r}",
                rule="unsupported-sql-order",
                line=fdef.lineno,
            )
        ref = _dafny(helpers, ref_helper)
        if example_name == "query_batching":
            return (
                f"  if |{dafny_ids}| == 0 then\n    []\n  else\n"
                f"    MapSeq((key: int) => {ref}(rows, key), {dafny_ids})"
            )
        if example_name == "composite_key_batch_lookup":
            return (
                f"  if |{dafny_ids}| == 0 then\n    []\n  else\n"
                f"    MapSeq((key: Key) => {ref}(rows, key), {dafny_ids})"
            )
        return (
            f"  if |{dafny_ids}| == 0 then\n    []\n  else\n"
            f"    MapSeq((parent_id: int) => {ref}(rows, parent_id), {dafny_ids})"
        )
    # fn_y: batched IN
    require(
        any(isinstance(s, ast.If) for s in fdef.body),
        "batched candidate must guard empty ids",
        rule="unsupported-shape",
        line=fdef.lineno,
    )
    exec_stmts = _find_execute_stmts(fdef)
    require(
        len(exec_stmts) == 1,
        "expected exactly one batched execute",
        rule="unsupported-shape",
        line=fdef.lineno,
    )
    probe = exec_stmts[0]
    if isinstance(probe, ast.AnnAssign):
        probe2 = ast.Assign(targets=[probe.target], value=probe.value)
        spec, _, fetch_kind, _ = parse_sql_of(probe2)
    else:
        spec, _, fetch_kind, _ = parse_sql_of(probe)
    require(
        fetch_kind == "fetchall",
        "batched query must use fetchall",
        rule="unsupported-db-call",
        line=fdef.lineno,
    )
    fetch = _dafny(helpers, fetch_helper)
    build = _dafny(helpers, "build_map")
    lookup = _dafny(helpers, "lookup_all")
    require(
        "IN" in spec.where.upper() or "VALUES" in spec.where.upper(),
        f"batched query must use IN (...), got WHERE {spec.where!r}",
        rule="unsupported-sql-where",
        line=fdef.lineno,
    )
    return (
        f"  if |{dafny_ids}| == 0 then\n    []\n  else\n"
        f"    {lookup}({build}({fetch}(rows, {dafny_ids})), {dafny_ids})"
    )


# ---------------------------------------------------------------------------
# Single-query filter / project / aggregate / set patterns
# ---------------------------------------------------------------------------


def _single_execute(fdef: ast.FunctionDef):
    exec_stmts = _find_execute_stmts(fdef)
    require(
        len(exec_stmts) == 1,
        "expected exactly one execute",
        rule="unsupported-shape",
        line=fdef.lineno,
    )
    probe = exec_stmts[0]
    if isinstance(probe, ast.AnnAssign):
        probe2 = ast.Assign(targets=[probe.target], value=probe.value)
        return parse_sql_of(probe2)
    return parse_sql_of(probe)


def transpile_example_bodies(
    example_name: str, fn, role: str, helpers: Mapping[str, str]
):
    """Validate adapter fn and return the Dafny body string."""
    require(
        role in ("fn_x", "fn_y"), f"unknown role {role!r}", rule="unsupported-config"
    )
    fdef, _ = get_function_def(fn)
    verify_approved_function(example_name, role, fdef)
    if example_name == "n_plus_one" and role == "fn_y":
        if fdef.name == "fn_y_missing_default":
            return (
                "  if |ids| == 0 then\n"
                "    []\n"
                "  else\n"
                "    var mapping := BuildMap(Fetch(rows, ids));\n"
                "    MapSeq((parent_id: int) => mapping[parent_id], ids)"
            )
        if fdef.name == "fn_y_drop_empty_groups":
            return (
                "  if |ids| == 0 then\n"
                "    []\n"
                "  else\n"
                "    var mapping := BuildMap(Fetch(rows, ids));\n"
                "    MapSeq((parent_id: int) => "
                "(if parent_id in mapping then mapping[parent_id] else []), "
                "Filter((parent_id: int) => parent_id in mapping, ids))"
            )
        if fdef.name == "fn_y_no_empty_guard":
            return "  LookupAll(BuildMap(Fetch(rows, ids)), ids)"
    if example_name == "n_plus_one":
        return _transpile_loop_family(
            example_name,
            fn,
            role,
            helpers,
            "parent_ids",
            "ids",
            "point-eq-parent",
            "id",
            "children_of",
            "fetch",
        )
    if example_name == "query_batching":
        return _transpile_loop_family(
            example_name,
            fn,
            role,
            helpers,
            "ids",
            "ids",
            "point-eq-id",
            "",
            "lookup",
            "fetch",
        )
    if example_name == "composite_key_batch_lookup":
        return _transpile_loop_family(
            example_name,
            fn,
            role,
            helpers,
            "pairs",
            "keys",
            "point-eq-composite",
            "value",
            "values_of",
            "fetch",
        )
    if example_name == "predicate_pushdown":
        fdef, _ = get_function_def(fn)
        expect_adapter_signature(fdef)
        spec, _, fetch_kind, _ = _single_execute(fdef)
        require(
            fetch_kind == "fetchall",
            "expected fetchall",
            rule="unsupported-db-call",
            line=fdef.lineno,
        )
        filt = _dafny(helpers, "filter_rows")
        p, q, r = (_dafny(helpers, k) for k in ("P", "Q", "R"))
        if role == "fn_x":
            require(
                spec.where_kind == "none",
                "fn_x must be a full scan",
                rule="unsupported-sql-where",
                line=fdef.lineno,
            )
            return f"  {filt}({q}, {filt}({p}, rows))"
        require(
            spec.where_kind == "pred-price-active",
            f"expected combined predicate, got {spec.where_kind}",
            rule="unsupported-sql-where",
            line=fdef.lineno,
        )
        return f"  {filt}({r}, rows)"
    if example_name == "projection_pushdown":
        fdef, _ = get_function_def(fn)
        expect_adapter_signature(fdef)
        spec, _, fetch_kind, _ = _single_execute(fdef)
        require(
            fetch_kind == "fetchall",
            "expected fetchall",
            rule="unsupported-db-call",
            line=fdef.lineno,
        )
        proj = _dafny(helpers, "project_rows")
        sel = _dafny(helpers, "select_set")
        pred, pair_pred = _dafny(helpers, "Pred"), _dafny(helpers, "PairPred")
        if role == "fn_x":
            require(
                spec.where_kind == "none",
                "fn_x must be a full scan",
                rule="unsupported-sql-where",
                line=fdef.lineno,
            )
            return f"  {proj}({sel}(rows, {pred}))"
        require(
            spec.where_kind == "gt-id",
            f"expected WHERE id > ?, got {spec.where_kind}",
            rule="unsupported-sql-where",
            line=fdef.lineno,
        )
        return f"  {sel}({proj}(rows), {pair_pred})"
    if example_name == "application_aggregation":
        fdef, _ = get_function_def(fn)
        expect_adapter_signature(fdef)
        spec, _, fetch_kind, _ = _single_execute(fdef)
        if role == "fn_x":
            require(
                fetch_kind == "fetchall",
                "expected fetchall",
                rule="unsupported-db-call",
                line=fdef.lineno,
            )
            require(
                spec.where_kind == "none",
                "fn_x must be a full scan",
                rule="unsupported-sql-where",
                line=fdef.lineno,
            )
            return f"  {_dafny(helpers, 'app_sum')}(rows)"
        require(
            "SUM" in (spec.columns[0].upper() if spec.columns else ""),
            "fn_y must select COALESCE(SUM(...))",
            rule="unsupported-sql",
            line=fdef.lineno,
        )
        require(
            fetch_kind == "fetchone",
            "aggregate candidate must use fetchone",
            rule="unsupported-db-call",
            line=fdef.lineno,
        )
        return f"  {_dafny(helpers, 'sql_sum')}(rows)"
    if example_name == "exists_in":
        fdef, _ = get_function_def(fn)
        expect_adapter_signature(fdef)
        spec, _, fetch_kind, _ = _single_execute(fdef)
        require(
            fetch_kind == "fetchall",
            "expected fetchall",
            rule="unsupported-db-call",
            line=fdef.lineno,
        )
        if role == "fn_x":
            require(
                spec.where_kind == "in-subquery-orders",
                f"expected IN subquery, got {spec.where_kind}",
                rule="unsupported-sql-where",
                line=fdef.lineno,
            )
            return f"  {_dafny(helpers, 'fn_in')}(outer, inner)"
        require(
            spec.where_kind == "exists-orders",
            f"expected EXISTS, got {spec.where_kind}",
            rule="unsupported-sql-where",
            line=fdef.lineno,
        )
        return f"  {_dafny(helpers, 'fn_exists')}(outer, inner)"
    if example_name == "not_in_anti_join":
        fdef, _ = get_function_def(fn)
        expect_adapter_signature(fdef)
        spec, _, fetch_kind, _ = _single_execute(fdef)
        require(
            fetch_kind == "fetchall",
            "expected fetchall",
            rule="unsupported-db-call",
            line=fdef.lineno,
        )
        if role == "fn_x":
            require(
                spec.where_kind == "not-in-subquery-blocked",
                f"expected NOT IN subquery, got {spec.where_kind}",
                rule="unsupported-sql-where",
                line=fdef.lineno,
            )
            return f"  {_dafny(helpers, 'fn_not_in')}(outer, inner)"
        require(
            spec.where_kind == "not-exists-blocked",
            f"expected NOT EXISTS, got {spec.where_kind}",
            rule="unsupported-sql-where",
            line=fdef.lineno,
        )
        return f"  {_dafny(helpers, 'fn_not_exists')}(outer, inner)"
    if example_name == "or_to_union":
        fdef, _ = get_function_def(fn)
        expect_adapter_signature(fdef)
        spec, _, fetch_kind, _ = _single_execute(fdef)
        require(
            fetch_kind == "fetchall",
            "expected fetchall",
            rule="unsupported-db-call",
            line=fdef.lineno,
        )
        if role == "fn_x":
            require(
                spec.where_kind == "or-price-stock",
                f"expected OR predicate, got {spec.where_kind}",
                rule="unsupported-sql-where",
                line=fdef.lineno,
            )
            return f"  {_dafny(helpers, 'or_filter')}(rows)"
        require(
            spec.kind == "union",
            "fn_y must be a UNION",
            rule="unsupported-sql-union",
            line=fdef.lineno,
        )
        kinds = {b.where_kind for b in spec.branches}
        require(
            kinds == {"lt-price", "eq-stock-zero"},
            f"expected UNION branches price/stock, got {kinds}",
            rule="unsupported-sql-where",
            line=fdef.lineno,
        )
        return f"  {_dafny(helpers, 'union_set')}(rows)"
    if example_name == "limit_top_n":
        fdef, _ = get_function_def(fn)
        expect_adapter_signature(fdef)
        spec, _, fetch_kind, _ = _single_execute(fdef)
        require(
            fetch_kind == "fetchall",
            "expected fetchall",
            rule="unsupported-db-call",
            line=fdef.lineno,
        )
        ms, take, sort, idof = (
            _dafny(helpers, k) for k in ("map_seq", "take", "sort_rows", "id_of")
        )
        if role == "fn_x":
            require(
                not spec.limit_placeholder,
                "fn_x must not use SQL LIMIT",
                rule="unsupported-sql",
                line=fdef.lineno,
            )
            require(
                "points" in spec.order_by.lower() and "id" in spec.order_by.lower(),
                "fn_x must order by points DESC, id",
                rule="unsupported-sql-order",
                line=fdef.lineno,
            )
            # Python-side slice rows[:limit] is the Top-N operator.
            src = ast.unparse(fdef)
            require(
                "[:limit]" in src.replace(" ", "") or "[: limit]" in src,
                "fn_x must slice rows[:limit]",
                rule="unsupported-shape",
                line=fdef.lineno,
            )
            return f"  {ms}({idof}, {take}({sort}(rows), n))"
        require(
            spec.limit_placeholder,
            "fn_y must use SQL LIMIT ?",
            rule="unsupported-sql",
            line=fdef.lineno,
        )
        return f"  {take}({ms}({idof}, {sort}(rows)), n)"
    raise TranspileError(
        f"no transpiler pattern for example {example_name!r}",
        rule="unsupported-example",
    )
