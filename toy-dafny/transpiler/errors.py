"""Stable transpiler rejection reasons."""

from __future__ import annotations


class TranspileError(Exception):
    """The adapter function is outside the supported transpile fragment."""

    def __init__(
        self,
        message: str,
        *,
        rule: str = "unsupported-construct",
        line: int | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.rule = rule
        self.line = line
