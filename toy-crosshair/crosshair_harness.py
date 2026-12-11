"""Run CrossHair's diffbehavior against the copied SQLite adapter examples."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class InputSpec:
    arguments: tuple[tuple[str, str], ...]
    rows: str
    params: str
    preconditions: tuple[str, ...] = ()


# CrossHair needs typed, copyable inputs. Each wrapper turns these values
# into a fresh SQLite database before calling the actual adapter.
INPUT_SPECS = {
    "n_plus_one": InputSpec(
        (("rows", "list[tuple[int, int]]"), ("parent_ids", "list[int]")),
        "rows",
        "{'parent_ids': parent_ids}",
    ),
    "query_batching": InputSpec(
        (("rows", "list[tuple[int, int]]"), ("ids", "list[int]")),
        "rows",
        "{'ids': ids}",
    ),
    "predicate_pushdown": InputSpec(
        (("rows", "list[tuple[int, int, int]]"), ("threshold", "int")),
        "rows",
        "{'threshold': threshold}",
    ),
    "projection_pushdown": InputSpec(
        (
            ("rows", "list[tuple[int, str, int, str]]"),
            ("threshold", "int"),
        ),
        "rows",
        "{'threshold': threshold}",
    ),
    "application_aggregation": InputSpec(
        (("rows", "list[tuple[int, int, str]]"),),
        "rows",
        "{}",
    ),
    "exists_in": InputSpec(
        (
            ("customers", "list[tuple[int, str]]"),
            ("orders", "list[tuple[int, int, int]]"),
        ),
        "{'customers': customers, 'orders': orders}",
        "{}",
    ),
    "not_in_anti_join": InputSpec(
        (
            ("customers", "list[tuple[int]]"),
            ("blocked", "list[tuple[int | None]]"),
        ),
        "{'customers': customers, 'blocked': blocked}",
        "{}",
        ("all(key is not None for (key,) in blocked)",),
    ),
    "or_to_union": InputSpec(
        (("rows", "list[tuple[int, int, int]]"), ("threshold", "int")),
        "rows",
        "{'threshold': threshold}",
    ),
    "limit_top_n": InputSpec(
        (("rows", "list[tuple[int, int]]"), ("limit", "int")),
        "rows",
        "{'limit': limit}",
        ("limit >= 0",),
    ),
    "composite_key_batch_lookup": InputSpec(
        (
            ("rows", "list[tuple[int, int, int]]"),
            ("pairs", "list[tuple[int, int]]"),
        ),
        "rows",
        "{'pairs': pairs}",
    ),
    "wrong_missing_default": InputSpec(
        (("rows", "list[tuple[int, int]]"), ("parent_ids", "list[int]")),
        "rows",
        "{'parent_ids': parent_ids}",
    ),
    "wrong_drop_empty_groups": InputSpec(
        (("rows", "list[tuple[int, int]]"), ("parent_ids", "list[int]")),
        "rows",
        "{'parent_ids': parent_ids}",
    ),
    "wrong_no_empty_guard": InputSpec(
        (("rows", "list[tuple[int, int]]"), ("parent_ids", "list[int]")),
        "rows",
        "{'parent_ids': parent_ids}",
    ),
}


@dataclass
class CrossHairReport:
    name: str
    status: str
    duration_s: float
    output: str
    command: list[str]
    include_out_of_domain: bool


def run_adapter(name: str, side: str, rows: Any, params: dict[str, Any]) -> Any:
    """Run one real adapter against its own in-memory database."""
    from examples.catalog import get as get_example
    from examples.wrong import WRONG_ADAPTERS

    try:
        from crosshair.libimpl.builtinslib import deep_realize
    except ImportError:
        deep_realize = None
    if deep_realize is not None:
        # sqlite3's C binding rejects CrossHair's symbolic int subclasses.
        rows, params = deep_realize((rows, params))

    if side not in ("fn_x", "fn_y"):
        raise ValueError(f"unknown adapter side: {side}")
    if name in WRONG_ADAPTERS:
        example = get_example("n_plus_one")
        adapter = example.fn_x if side == "fn_x" else WRONG_ADAPTERS[name]
    else:
        example = get_example(name)
        adapter = getattr(example, side)

    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(example.schema)
        example.seed(conn, rows)
        return adapter(conn, params)
    finally:
        conn.close()


def _target_source(name: str, *, include_out_of_domain: bool = False) -> str:
    spec = INPUT_SPECS[name]
    functions = []
    for side in ("fn_x", "fn_y"):
        arguments = ", ".join(f"{arg}: {annotation}" for arg, annotation in spec.arguments)
        preconditions = ""
        if not include_out_of_domain:
            preconditions = "".join(
                f"    assert {condition}, 'outside the comparison domain'\n"
                for condition in spec.preconditions
            )
        functions.append(
            f"def {name}_{side}({arguments}) -> object:\n"
            f"{preconditions}"
            f"    return run_adapter({name!r}, {side!r}, {spec.rows}, {spec.params})"
        )
    return (
        "from crosshair_harness import run_adapter\n\n"
        + "\n\n".join(functions)
        + "\n"
    )


def _status(returncode: int, output: str) -> str:
    if "Given:" in output:
        return "DIFFERENCE_FOUND"
    if "No differences found." in output:
        return "NO_DIFFERENCES_FOUND"
    if "No module named 'crosshair'" in output or "No module named crosshair" in output:
        return "UNAVAILABLE"
    if "SideEffectDetected" in output or "Error binding parameter" in output:
        return "UNSUPPORTED"
    if returncode != 0:
        return "ERROR"
    return "UNKNOWN"


def run_diffbehavior(
    name: str,
    *,
    per_condition_timeout: float = 5.0,
    include_out_of_domain: bool = False,
) -> CrossHairReport:
    """Compare one pair, using CrossHair's built-in diffbehavior command."""
    if name not in INPUT_SPECS:
        raise KeyError(f"no CrossHair input model for {name!r}")
    if per_condition_timeout <= 0:
        raise ValueError("per_condition_timeout must be positive")

    with tempfile.TemporaryDirectory(prefix="toy-crosshair-") as temp:
        target = Path(temp) / "crosshair_targets.py"
        target.write_text(
            _target_source(name, include_out_of_domain=include_out_of_domain),
            encoding="utf-8",
        )
        command = [
            sys.executable,
            "-m",
            "crosshair",
            "diffbehavior",
            "--unblock",
            r"sqlite3.connect:\:memory\:",
            "sqlite3.connect/handle",
            "--exception_equivalence",
            "TYPE_AND_MESSAGE",
            "--per_condition_timeout",
            str(per_condition_timeout),
            f"crosshair_targets.{name}_fn_x",
            f"crosshair_targets.{name}_fn_y",
        ]
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            [temp, str(ROOT), env.get("PYTHONPATH", "")]
        ).rstrip(os.pathsep)
        started = time.monotonic()
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=max(30.0, per_condition_timeout * 3 + 10),
                cwd=ROOT,
                env=env,
                check=False,
            )
            output = "\n".join(
                part for part in (result.stdout, result.stderr) if part
            ).strip()
            status = _status(result.returncode, output)
        except subprocess.TimeoutExpired as exc:
            parts = (exc.stdout, exc.stderr)
            output = "\n".join(
                part.decode(errors="replace") if isinstance(part, bytes) else part
                for part in parts
                if part
            ).strip()
            status = "TIMED_OUT"

        return CrossHairReport(
            name=name,
            status=status,
            duration_s=round(time.monotonic() - started, 3),
            output=output,
            command=command,
            include_out_of_domain=include_out_of_domain,
        )


def human_summary(report: CrossHairReport) -> str:
    lines = [
        f"{report.status:<22} {report.name} ({report.duration_s:.2f}s)",
        "  CrossHair diffbehavior compares the actual Python/SQLite adapters.",
    ]
    domain = (
        "including model-precondition violations"
        if report.include_out_of_domain
        else "pair comparison assumptions"
    )
    lines.append(f"  input domain : {domain}")
    if report.status == "NO_DIFFERENCES_FOUND":
        lines.append("  This is bounded search, not a proof of equivalence.")
    if report.status == "UNAVAILABLE":
        lines.append(
            "  Install CrossHair with: uv sync --all-packages --extra crosshair"
        )
    if report.output:
        lines.extend(f"  {line}" for line in report.output.splitlines())
    return "\n".join(lines)
