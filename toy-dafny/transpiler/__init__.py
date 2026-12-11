"""Fail-closed Python adapter -> Dafny model transpiler.

The transpiler converts the *actual* SQLite adapter functions (``fn_x`` /
``fn_y`` taking ``(conn, params)``) into Dafny function bodies.  It does not
translate arbitrary Python.  Each supported rewrite pattern has an explicit
handler that validates both the Python AST shape and the SQL string shape;
anything else raises :class:`TranspileError` with a stable rule id.

The current admission boundary is intentionally narrower than a syntax
translator: only complete function ASTs pinned in ``approved.py`` are admitted.
That prevents a changed body from being silently mapped to a stale Dafny model.

This mirrors the Veripy Dafny backend discipline (direct AST lowering +
fail-closed admission) without depending on Veripy and without requiring
source annotations.
"""

from __future__ import annotations

from transpiler.errors import TranspileError
from transpiler.patterns import transpile_example_bodies


def transpile_adapter(fn, *, example_name: str, role: str, helpers) -> str:
    """Transpile one adapter function to a Dafny body fragment."""
    return transpile_example_bodies(example_name, fn, role, helpers)


__all__ = ["TranspileError", "transpile_adapter"]
