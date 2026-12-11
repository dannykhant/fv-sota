#!/usr/bin/env python3
"""Compare copied SQLite adapter pairs with CrossHair."""

from __future__ import annotations

import argparse
import json
import sys

from crosshair_harness import (
    INPUT_SPECS,
    human_summary,
    run_diffbehavior,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="list example and wrong-candidate pairs")

    diff_parser = subparsers.add_parser(
        "diff", help="search for a behavioral difference between fn_x and fn_y"
    )
    diff_parser.add_argument("name", choices=sorted(INPUT_SPECS))
    diff_parser.add_argument("--json", action="store_true", help="emit JSON")
    diff_parser.add_argument("--per-condition-timeout", type=float, default=5.0)
    diff_parser.add_argument(
        "--include-out-of-domain",
        action="store_true",
        help="also search inputs excluded by the pair's comparison assumptions",
    )

    args = parser.parse_args(argv)
    if args.command == "list":
        print("\n".join(sorted(INPUT_SPECS)))
        return 0

    report = run_diffbehavior(
        args.name,
        per_condition_timeout=args.per_condition_timeout,
        include_out_of_domain=args.include_out_of_domain,
    )
    if args.json:
        print(
            json.dumps(
                {
                    "crosshair": {
                        "name": report.name,
                        "status": report.status,
                        "duration_s": report.duration_s,
                        "output": report.output,
                        "command": report.command,
                        "include_out_of_domain": report.include_out_of_domain,
                        "proof": False,
                    }
                },
                indent=2,
            )
        )
    else:
        print(human_summary(report))
    return {
        "NO_DIFFERENCES_FOUND": 0,
        "DIFFERENCE_FOUND": 1,
    }.get(report.status, 2)


if __name__ == "__main__":
    sys.exit(main())
