"""Admission checks for generated Dafny proof sidecars.

Proof sidecars may contain proved lemmas only. They cannot introduce model
functions, methods, assumptions, imports, or other declarations that could
change the executable model or escape verification.
"""

from __future__ import annotations

import re

from transpiler.errors import TranspileError


_FORBIDDEN = frozenset(
    {
        "assume",
        "axiom",
        "method",
        "import",
        "include",
        "print",
        "expect",
        "twostate",
        "iterator",
        "class",
        "trait",
        "module",
        "new",
        "modifies",
    }
)


def validate_proof_sidecar(text: str, *, name: str = "proof sidecar") -> None:
    """Require a sequence of fully-bodied lemma declarations, and nothing else."""
    # Current proof packs need no string literals. Reject rather than let
    # comments or strings disguise tokens/braces from this small validator.
    stripped = re.sub(r"//[^\n]*", "", text)
    if '"' in stripped or "'@" in stripped or "{:" in stripped:
        raise TranspileError(
            f"{name}: strings and Dafny attributes are not admitted",
            rule="sidecar-forbidden",
        )
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_']*|[{}]|\S", stripped)
    for token in tokens:
        if token in _FORBIDDEN:
            raise TranspileError(
                f"{name}: forbidden token {token!r}",
                rule="sidecar-forbidden",
            )

    declarations = 0
    in_signature = False
    in_body = False
    depth = 0
    for raw_line in stripped.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if not in_body:
            if line.startswith("lemma "):
                if in_signature:
                    raise TranspileError(
                        f"{name}: a lemma declaration has no body",
                        rule="sidecar-bodiless",
                    )
                declarations += 1
                in_signature = True
                continue
            if not in_signature:
                raise TranspileError(
                    f"{name}: top-level declarations must be lemmas",
                    rule="sidecar-declaration",
                )
            # Sidecar templates use the unambiguous canonical form with the
            # executable lemma body opening brace on its own line. Braces in
            # set/map displays in ensures clauses therefore cannot be
            # mistaken for a declaration body.
            if line == "{":
                in_signature = False
                in_body = True
                depth = 1
            continue

        depth += line.count("{") - line.count("}")
        if depth == 0:
            in_body = False
        elif depth < 0:
            raise TranspileError(
                f"{name}: unmatched closing brace",
                rule="sidecar-braces",
            )
    if depth != 0:
        raise TranspileError(
            f"{name}: unclosed lemma body",
            rule="sidecar-braces",
        )
    if not declarations or in_signature or in_body:
        raise TranspileError(
            f"{name}: every sidecar lemma must have a body",
            rule="sidecar-bodiless",
        )
