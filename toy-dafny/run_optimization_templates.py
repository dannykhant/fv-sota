#!/usr/bin/env python3
"""Verify the Dafny pattern templates for every KB query-rewrite technique.

Each template is a standalone Dafny file (plus the shared PatternLib) that
proves an equivalence, a safety gate, or a cost reduction. This runner is the
deterministic compatibility check Adco can call after rendering a candidate.

Usage:
    python3 run_optimization_templates.py
    python3 run_optimization_templates.py --json
    python3 run_optimization_templates.py --only 10,11,31
    python3 run_optimization_templates.py --list

Environment:
    DAFNY=/path/to/dafny  (defaults to `dafny` on PATH)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
TEMPLATE_DIR = ROOT / "templates" / "optimizations"
REGISTRY_PATH = TEMPLATE_DIR / "registry.json"
LIB_PATH = TEMPLATE_DIR / "PatternLib.dfy"


def load_registry() -> dict[str, Any]:
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    templates = registry.get("templates", [])
    ids = [t["kb_id"] for t in templates]
    if sorted(ids) != list(range(1, 32)):
        raise SystemExit(
            f"registry must contain KB ids 1..31 exactly once; got {sorted(ids)}"
        )
    files = [t["file"] for t in templates]
    if len(files) != len(set(files)):
        raise SystemExit("registry contains duplicate file names")
    return registry


def find_dafny() -> str:
    configured = os.environ.get("DAFNY")
    if configured:
        return configured
    found = shutil.which("dafny")
    if not found:
        raise SystemExit("dafny not found; install Dafny or set DAFNY=/path/to/dafny")
    return found


def dafny_version(dafny: str) -> str:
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


def verify_file(dafny: str, path: Path, timeout: int) -> dict[str, Any]:
    started = time.monotonic()
    try:
        result = subprocess.run(
            [dafny, "verify", "--verify-included-files", str(path)],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            cwd=str(path.parent),
        )
    except subprocess.TimeoutExpired:
        return {
            "file": path.name,
            "ok": False,
            "duration_s": round(time.monotonic() - started, 3),
            "returncode": None,
            "output": f"timed out after {timeout}s",
        }
    except OSError as exc:
        return {
            "file": path.name,
            "ok": False,
            "duration_s": round(time.monotonic() - started, 3),
            "returncode": None,
            "output": str(exc),
        }

    output = "\n".join(part for part in (result.stdout, result.stderr) if part).strip()
    return {
        "file": path.name,
        "ok": result.returncode == 0,
        "duration_s": round(time.monotonic() - started, 3),
        "returncode": result.returncode,
        "output": output,
    }


def selected_templates(
    templates: list[dict[str, Any]], only: str | None
) -> list[dict[str, Any]]:
    if not only:
        return templates
    wanted = {part.strip().lower() for part in only.split(",") if part.strip()}
    chosen = []
    for template in templates:
        keys = {
            str(template["kb_id"]),
            template["kb_name"].lower(),
            template["file"].lower(),
        }
        if keys & wanted:
            chosen.append(template)
    missing = wanted - {
        key
        for template in chosen
        for key in {
            str(template["kb_id"]),
            template["kb_name"].lower(),
            template["file"].lower(),
        }
    }
    if missing:
        raise SystemExit(f"unknown --only selection(s): {', '.join(sorted(missing))}")
    return chosen


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit a JSON report")
    parser.add_argument(
        "--only",
        help="comma-separated KB ids, names, or file names to verify",
    )
    parser.add_argument("--list", action="store_true", help="list templates and exit")
    parser.add_argument(
        "--timeout",
        type=int,
        default=180,
        help="verification timeout per file in seconds (default: 180)",
    )
    parser.add_argument(
        "--skip-lib",
        action="store_true",
        help="do not verify PatternLib separately (included files are still checked)",
    )
    args = parser.parse_args(argv)

    registry = load_registry()
    templates = selected_templates(registry["templates"], args.only)

    if args.list:
        for template in templates:
            print(
                f"{template['kb_id']:>2}  {template['kb_name']:<34} "
                f"{template['proof_status']:<28} {template['file']}"
            )
        return 0

    dafny = find_dafny()
    version = dafny_version(dafny)
    report: dict[str, Any] = {
        "dafny": dafny,
        "dafny_version": version,
        "registry": str(REGISTRY_PATH),
        "templates": [],
        "library": None,
    }

    if not args.skip_lib:
        report["library"] = verify_file(dafny, LIB_PATH, args.timeout)

    for template in templates:
        path = TEMPLATE_DIR / template["file"]
        if not path.exists():
            result = {
                "file": template["file"],
                "ok": False,
                "duration_s": 0.0,
                "returncode": None,
                "output": "file does not exist",
            }
        else:
            result = verify_file(dafny, path, args.timeout)
        result.update(
            {
                "kb_id": template["kb_id"],
                "kb_name": template["kb_name"],
                "proof_kind": template["proof_kind"],
                "proof_status": template["proof_status"],
            }
        )
        report["templates"].append(result)
        if not args.json:
            marker = "OK  " if result["ok"] else "FAIL"
            print(
                f"{marker} {template['kb_id']:>2} {template['kb_name']:<34} "
                f"{result['duration_s']:>6.2f}s"
            )

    lib_ok = report["library"] is None or report["library"]["ok"]
    all_ok = lib_ok and all(item["ok"] for item in report["templates"])
    report["ok"] = all_ok

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        failures = [item for item in report["templates"] if not item["ok"]]
        print()
        print(
            f"{len(report['templates']) - len(failures)}/{len(report['templates'])} "
            f"templates verified with Dafny {version}"
        )
        if report["library"] is not None and not report["library"]["ok"]:
            print("PatternLib.dfy failed:")
            print(report["library"]["output"])
        for failure in failures:
            print(f"\n{failure['file']} failed:")
            print(failure["output"])

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
