#!/usr/bin/env python3
"""CLI for the 10 executable Python -> Dafny rewrite examples.

Each example has:
  - a real Python fnX and fnY running against SQLite,
  - a Python -> Dafny transpiler converting fnX/fnY into model bodies,
  - a per-technique Dafny template,
  - deterministic rendering to generated/examples/<name>.dfy,
  - a Dafny equivalence proof,
  - SQLite differential cases.

The adapter functions are the transpiler inputs. Test schemas, seeders, cases,
and Dafny configuration live separately under examples/fixtures/.

Commands:
    python3 toy_harness.py list
    python3 toy_harness.py transpile n_plus_one
    python3 toy_harness.py render n_plus_one
    python3 toy_harness.py show n_plus_one
    python3 toy_harness.py run n_plus_one
    python3 toy_harness.py run n_plus_one --differential
    python3 toy_harness.py run-all
    python3 toy_harness.py run-all --json
    python3 toy_harness.py list-wrong
    python3 toy_harness.py run-wrong-all

Status policy:
    PROVED      Dafny proved FnX == FnYCandidate for all modeled inputs
    REFUTED     only with --differential, when a safe SQLite case diverges
    UNKNOWN     Dafny failed/timed out; or an optional differential safety
                case did not diverge
    UNSUPPORTED template/render/transpiler admission failure
"""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from examples.base import Case, Example  # noqa: E402
from examples.catalog import EXAMPLES, get as get_example  # noqa: E402
from examples.wrong import WRONG_EXAMPLES, get_wrong  # noqa: E402

DEFAULT_OUT = ROOT / "generated" / "examples"
DEFAULT_WRONG_OUT = ROOT / "generated" / "wrong"
DEFAULT_TIMEOUT = 180


@contextmanager
def count_queries(conn: sqlite3.Connection) -> Iterator[list[str]]:
    statements: list[str] = []

    def trace(sql: str) -> None:
        if sql.strip():
            statements.append(sql)

    conn.set_trace_callback(trace)
    try:
        yield statements
    finally:
        conn.set_trace_callback(None)


def find_dafny(configured: str | None) -> str | None:
    if configured:
        return configured
    env = os.environ.get("DAFNY")
    if env:
        return env
    return shutil.which("dafny")


def dafny_version(dafny: str | None) -> str:
    if not dafny:
        return "not found"
    try:
        result = subprocess.run(
            [dafny, "--version"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"unavailable ({exc})"
    text = (result.stdout or result.stderr).strip()
    return text.splitlines()[0] if text else "unknown"


def render_example(example: Example, out_dir: Path) -> tuple[Path, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact = out_dir / f"{example.name}.dfy"
    text, proof_text = example.render_artifacts(artifact)
    artifact.write_text(text, encoding="utf-8")
    proof_artifact = artifact.with_name(artifact.stem + ".proofs.dfy")
    proof_artifact.write_text(proof_text, encoding="utf-8")
    return artifact, text


def artifact_hashes(artifact: Path, model_text: str) -> dict[str, str]:
    """Hash both generated inputs to Dafny; the model includes its sidecar."""
    proof_artifact = artifact.with_name(artifact.stem + ".proofs.dfy")
    proof_text = proof_artifact.read_text(encoding="utf-8")
    model_hash = hashlib.sha256(model_text.encode("utf-8")).hexdigest()
    proof_hash = hashlib.sha256(proof_text.encode("utf-8")).hexdigest()
    combined = hashlib.sha256(
        model_text.encode("utf-8") + b"\0" + proof_text.encode("utf-8")
    ).hexdigest()
    return {
        "artifact_hash": combined,
        "model_hash": model_hash,
        "proof_sidecar_hash": proof_hash,
        "proof_sidecar": str(proof_artifact),
    }


def verify_artifact(
    artifact: Path, dafny: str | None, timeout: int
) -> dict[str, Any]:
    if not dafny:
        return {
            "ok": False,
            "returncode": None,
            "duration_s": 0.0,
            "output": "dafny not found; set DAFNY or install dafny",
        }
    started = time.monotonic()
    try:
        result = subprocess.run(
            [dafny, "verify", "--verify-included-files", str(artifact)],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            cwd=str(artifact.parent),
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "returncode": None,
            "duration_s": round(time.monotonic() - started, 3),
            "output": f"timed out after {timeout}s",
        }
    except OSError as exc:
        return {
            "ok": False,
            "returncode": None,
            "duration_s": round(time.monotonic() - started, 3),
            "output": str(exc),
        }
    output = "\n".join(
        part for part in (result.stdout, result.stderr) if part
    ).strip()
    return {
        "ok": result.returncode == 0,
        "returncode": result.returncode,
        "duration_s": round(time.monotonic() - started, 3),
        "output": output,
    }


def run_case(example: Example, case: Case) -> dict[str, Any]:
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(example.schema)
        example.seed(conn, case.rows)
        try:
            with count_queries(conn) as queries_x:
                value_x = example.fn_x(conn, dict(case.params))
            with count_queries(conn) as queries_y:
                value_y = example.fn_y(conn, dict(case.params))
        except Exception as exc:  # noqa: BLE001 - runtime result is part of the gate
            return {
                "case": case.name,
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
                "queries_x": 0,
                "queries_y": 0,
                "x": None,
                "y": None,
                "expected_divergence": case.expect_divergence,
                "note": case.note,
            }
        equal = value_x == value_y
        ok = (not equal) if case.expect_divergence else equal
        return {
            "case": case.name,
            "ok": ok,
            "equal": equal,
            "x": value_x,
            "y": value_y,
            "queries_x": len(queries_x),
            "queries_y": len(queries_y),
            "expected_divergence": case.expect_divergence,
            "note": case.note,
        }
    finally:
        conn.close()


def run_differential(example: Example) -> dict[str, Any]:
    safe_results = [run_case(example, case) for case in example.cases]
    negative_results = [run_case(example, case) for case in example.negative_cases]
    safe_ok = all(item["ok"] for item in safe_results)
    negative_ok = all(item["ok"] for item in negative_results)
    return {
        "ok": safe_ok and negative_ok,
        "safe_ok": safe_ok,
        "negative_ok": negative_ok,
        "cases": safe_results,
        "negative_cases": negative_results,
    }


def run_example(
    example: Example,
    out_dir: Path,
    dafny: str | None,
    timeout: int,
    differential_check: bool = False,
) -> dict[str, Any]:
    report: dict[str, Any] = {
        "example": example.name,
        "kb_id": example.kb_id,
        "kb_name": example.kb_name,
        "template": str(example.template_path()),
        "status": "UNKNOWN",
        "reason": "",
    }
    try:
        artifact, text = render_example(example, out_dir)
    except Exception as exc:  # noqa: BLE001 - render/transpiler failure
        report.update(
            {
                "status": "UNSUPPORTED",
                "reason": f"render failed: {type(exc).__name__}: {exc}",
            }
        )
        return report

    report.update(
        {
            "artifact": str(artifact),
            **artifact_hashes(artifact, text),
            "source_hash": example.source_hash(),
            "schema_hash": example.schema_hash(),
        }
    )

    dafny_result = verify_artifact(artifact, dafny, timeout)
    report["dafny"] = dafny_result

    if not dafny_result["ok"]:
        report["status"] = "UNKNOWN"
        report["reason"] = "Dafny did not prove FnX == FnYCandidate (not a refutation)"
    else:
        report["status"] = "PROVED"
        report["reason"] = "Dafny proved FnX == FnYCandidate for all modeled inputs"

    # Differential execution compares the two Python/SQLite adapters on the
    # listed cases. It does not execute or validate the generated Dafny model.
    if differential_check:
        differential = run_differential(example)
        report["differential"] = differential
        if not differential["safe_ok"]:
            report["status"] = "REFUTED"
            report["reason"] = "a safe SQLite differential case diverged"
        elif not differential["negative_ok"]:
            report["status"] = "UNKNOWN"
            report["reason"] = "an expected-divergence safety case did not diverge"
        elif not dafny_result["ok"]:
            report["status"] = "UNKNOWN"
            report["reason"] = "Dafny did not prove the rewrite (not a refutation)"
        else:
            report["status"] = "PROVED"
            report["reason"] = (
                "Dafny proved the generated models equivalent; Python adapter "
                "differential cases also passed"
            )
    return report


def run_wrong_example(
    wrong,
    out_dir: Path,
    dafny: str | None,
    timeout: int,
) -> dict[str, Any]:
    report: dict[str, Any] = {
        "wrong_example": wrong.name,
        "description": wrong.description,
        "expected_failure": wrong.expected_failure,
        "status": "UNKNOWN",
        "reason": "",
    }
    try:
        artifact, text = render_example(wrong.example, out_dir)
    except Exception as exc:  # noqa: BLE001 - render/transpiler failure
        report.update(
            {
                "status": "UNSUPPORTED",
                "reason": f"render failed: {type(exc).__name__}: {exc}",
            }
        )
        return report

    report.update(
        {
            "artifact": str(artifact),
            **artifact_hashes(artifact, text),
        }
    )
    dafny_result = verify_artifact(artifact, dafny, timeout)
    report["dafny"] = dafny_result
    if dafny_result["ok"]:
        report["status"] = "UNEXPECTEDLY_PROVED"
        report["reason"] = "Dafny accepted the incorrect candidate"
    else:
        report["status"] = "REJECTED"
        report["reason"] = "Dafny rejected the incorrect candidate"
    return report


def human_wrong_summary(report: dict[str, Any]) -> str:
    lines = [
        f"{report['status']:<18} {report['wrong_example']}",
        f"  description : {report['description']}",
        f"  expected    : {report['expected_failure']}",
    ]
    dafny = report.get("dafny")
    if dafny:
        lines.append(
            f"  dafny       : {'accepted' if dafny['ok'] else 'rejected'} "
            f"in {dafny['duration_s']:.2f}s"
        )
        if not dafny["ok"]:
            first_error = next(
                (line.strip() for line in dafny["output"].splitlines() if "Error:" in line),
                "",
            )
            if first_error:
                lines.append(f"  error       : {first_error}")
    if report.get("artifact"):
        lines.append(f"  artifact    : {report['artifact']}")
    if report.get("reason"):
        lines.append(f"  reason      : {report['reason']}")
    return "\n".join(lines)


def human_summary(report: dict[str, Any]) -> str:
    lines = [
        f"{report['status']:<11} {report['example']}  "
        f"(KB {report['kb_id']} {report['kb_name']})",
    ]
    dafny = report.get("dafny")
    if dafny:
        lines.append(
            f"  formal proof : {'PROVED' if dafny['ok'] else 'FAILED'} "
            f"in {dafny['duration_s']:.2f}s"
        )
    differential = report.get("differential")
    if differential:
        safe_pass = sum(1 for c in differential["cases"] if c["ok"])
        neg_pass = sum(1 for c in differential["negative_cases"] if c["ok"])
        lines.append(
            f"  differential : {safe_pass}/{len(differential['cases'])} safe, "
            f"{neg_pass}/{len(differential['negative_cases'])} negative"
        )
        for case in differential["cases"]:
            mark = "ok" if case["ok"] else "FAIL"
            lines.append(
                f"    {mark:<4} {case['case']:<34} "
                f"queries {case['queries_x']} vs {case['queries_y']}"
            )
        for case in differential["negative_cases"]:
            mark = "ok" if case["ok"] else "FAIL"
            lines.append(
                f"    {mark:<4} {case['case']:<34} expected divergence"
            )
    if report.get("artifact"):
        lines.append(f"  artifact     : {report['artifact']}")
    if report.get("reason"):
        lines.append(f"  reason       : {report['reason']}")
    return "\n".join(lines)


def list_examples() -> str:
    lines = [
        f"{'example':<28} {'KB':>3} {'technique':<34} {'cases':>5} {'negative':>8}",
        "-" * 84,
    ]
    for example in EXAMPLES:
        lines.append(
            f"{example.name:<28} {example.kb_id:>3} {example.kb_name:<34} "
            f"{len(example.cases):>5} {len(example.negative_cases):>8}"
        )
    return "\n".join(lines)


def show_example(example: Example, out_dir: Path) -> str:
    artifact, text = render_example(example, out_dir)
    proof_artifact = artifact.with_name(artifact.stem + ".proofs.dfy")
    lines = [
        f"example: {example.name}",
        f"template: {example.template_path()}",
        f"artifact: {artifact}",
        f"proof sidecar: {proof_artifact}",
        "transpiler: adapter -> Dafny (reviewed AST allowlist)",
        "",
        "Python DB adapter fnX:",
        inspect.getsource(example.fn_x).rstrip(),
        "",
        "Python DB adapter fnY:",
        inspect.getsource(example.fn_y).rstrip(),
        "",
    ]
    lines += [
        "Generated Dafny model (includes the checked proof sidecar):",
        text,
    ]
    return "\n".join(lines)


def transpile_example_text(example: Example) -> str:
    from transpiler.patterns import transpile_example_bodies

    body_x = transpile_example_bodies(
        example.name, example.fn_x, "fn_x", example.dafny_helpers
    )
    body_y = transpile_example_bodies(
        example.name, example.fn_y, "fn_y", example.dafny_helpers
    )
    return "\n".join(
        [
            f"example: {example.name}",
            "",
            "Dafny FnX body (transpiled from fn_x):",
            body_x.rstrip(),
            "",
            "Dafny FnYCandidate body (transpiled from fn_y):",
            body_y.rstrip(),
        ]
    )


def normalize_global_args(argv: list[str]) -> list[str]:
    """Allow global flags before or after the subcommand."""
    bool_flags = {"--json", "--differential"}
    value_flags = {"--out", "--dafny", "--timeout"}
    front: list[str] = []
    rest: list[str] = []
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg in bool_flags:
            front.append(arg)
            index += 1
        elif arg in value_flags:
            if index + 1 >= len(argv):
                rest.append(arg)
                index += 1
            else:
                front.extend([arg, argv[index + 1]])
                index += 2
        elif any(arg.startswith(flag + "=") for flag in value_flags):
            front.append(arg)
            index += 1
        else:
            rest.append(arg)
            index += 1
    return front + rest


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    argv = normalize_global_args(argv)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="artifact directory")
    parser.add_argument("--dafny", default=None, help="path to dafny")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument(
        "--differential",
        action="store_true",
        help="also run SQLite differential/model-fidelity cases (not part of the proof)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="list the 10 examples")
    subparsers.add_parser("list-wrong", help="list deliberately incorrect fnY examples")

    render_parser = subparsers.add_parser("render", help="render one example")
    render_parser.add_argument("name", choices=[e.name for e in EXAMPLES])

    subparsers.add_parser("render-all", help="render all 10 examples")

    show_parser = subparsers.add_parser("show", help="show Python fnX/fnY and rendered Dafny")
    show_parser.add_argument("name", choices=[e.name for e in EXAMPLES])

    transpile_parser = subparsers.add_parser(
        "transpile", help="show Dafny bodies transpiled from fn_x/fn_y"
    )
    transpile_parser.add_argument("name", choices=[e.name for e in EXAMPLES])

    run_parser = subparsers.add_parser("run", help="render and formally verify one example")
    run_parser.add_argument("name", choices=[e.name for e in EXAMPLES])

    subparsers.add_parser("run-all", help="run all 10 examples")

    wrong_parser = subparsers.add_parser(
        "run-wrong", help="render and expect Dafny to reject one incorrect fnY"
    )
    wrong_parser.add_argument("name", choices=[w.name for w in WRONG_EXAMPLES])
    subparsers.add_parser(
        "run-wrong-all", help="expect Dafny to reject all incorrect fnY examples"
    )

    args = parser.parse_args(argv)

    if args.command == "list":
        if args.json:
            print(
                json.dumps(
                    [
                        {
                            "name": e.name,
                            "kb_id": e.kb_id,
                            "kb_name": e.kb_name,
                            "template": str(e.template_path()),
                            "cases": len(e.cases),
                            "negative_cases": len(e.negative_cases),
                        }
                        for e in EXAMPLES
                    ],
                    indent=2,
                )
            )
        else:
            print(list_examples())
        return 0

    if args.command == "list-wrong":
        if args.json:
            print(
                json.dumps(
                    [
                        {
                            "name": wrong.name,
                            "description": wrong.description,
                            "expected_failure": wrong.expected_failure,
                            "template": str(wrong.example.template_path()),
                        }
                        for wrong in WRONG_EXAMPLES
                    ],
                    indent=2,
                )
            )
        else:
            for wrong in WRONG_EXAMPLES:
                print(f"{wrong.name:<28} {wrong.description}")
        return 0

    if args.command in {"run-wrong", "run-wrong-all"}:
        dafny = find_dafny(args.dafny)
        version = dafny_version(dafny)
        wrongs = (
            WRONG_EXAMPLES
            if args.command == "run-wrong-all"
            else [get_wrong(args.name)]
        )
        reports = [
            run_wrong_example(wrong, DEFAULT_WRONG_OUT, dafny, args.timeout)
            for wrong in wrongs
        ]
        if args.json:
            print(
                json.dumps(
                    {
                        "dafny": dafny,
                        "dafny_version": version,
                        "wrong_examples": reports,
                        "ok": all(r["status"] == "REJECTED" for r in reports),
                    },
                    indent=2,
                )
            )
        else:
            for report in reports:
                print(human_wrong_summary(report))
                print()
            rejected = sum(1 for r in reports if r["status"] == "REJECTED")
            print(
                f"{rejected}/{len(reports)} wrong candidates rejected with Dafny {version}"
            )
        return 0 if all(r["status"] == "REJECTED" for r in reports) else 1

    if args.command == "render-all":
        results = []
        for example in EXAMPLES:
            artifact, text = render_example(example, args.out)
            results.append(
                {
                    "example": example.name,
                    "artifact": str(artifact),
                    **artifact_hashes(artifact, text),
                }
            )
            if not args.json:
                print(f"wrote {artifact}")
        if args.json:
            print(json.dumps(results, indent=2))
        return 0

    if args.command in {"render", "show", "transpile"}:
        example = get_example(args.name)
        if args.command == "transpile":
            from transpiler.errors import TranspileError

            try:
                text = transpile_example_text(example)
            except TranspileError as exc:
                if args.json:
                    print(
                        json.dumps(
                            {
                                "example": example.name,
                                "status": "UNSUPPORTED",
                                "rule": exc.rule,
                                "reason": exc.message,
                            },
                            indent=2,
                        )
                    )
                else:
                    print(f"UNSUPPORTED {example.name}: [{exc.rule}] {exc.message}")
                return 1
            if args.json:
                from transpiler.patterns import transpile_example_bodies

                print(
                    json.dumps(
                        {
                            "example": example.name,
                            "fn_x_body": transpile_example_bodies(
                                example.name, example.fn_x, "fn_x",
                                example.dafny_helpers,
                            ),
                            "fn_y_body": transpile_example_bodies(
                                example.name, example.fn_y, "fn_y",
                                example.dafny_helpers,
                            ),
                        },
                        indent=2,
                    )
                )
            else:
                print(text)
            return 0
        if args.command == "render":
            artifact, text = render_example(example, args.out)
            result = {
                "example": example.name,
                "artifact": str(artifact),
                **artifact_hashes(artifact, text),
            }
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(f"wrote {artifact}")
                print(f"hash  {result['artifact_hash']}")
            return 0
        print(show_example(example, args.out))
        return 0

    dafny = find_dafny(args.dafny)
    version = dafny_version(dafny)
    examples = EXAMPLES if args.command == "run-all" else [get_example(args.name)]
    reports = [
        run_example(
            example,
            args.out,
            dafny,
            args.timeout,
            differential_check=args.differential,
        )
        for example in examples
    ]

    if args.json:
        print(
            json.dumps(
                {
                    "dafny": dafny,
                    "dafny_version": version,
                    "examples": reports,
                    "ok": all(r["status"] == "PROVED" for r in reports),
                },
                indent=2,
            )
        )
    else:
        for report in reports:
            print(human_summary(report))
            print()
        proved = sum(1 for report in reports if report["status"] == "PROVED")
        print(f"{proved}/{len(reports)} examples PROVED with Dafny {version}")

    return 0 if all(report["status"] == "PROVED" for report in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
