# toy-crosshair: behavioral comparison harness

Runs CrossHair's `diffbehavior` over self-contained copies of the Python `fn_x`
/ `fn_y` adapters and their SQLite schemas and seeders. This directory has its
own examples, catalog, and harness; it does not import from or depend on another
project in the workspace.

## Setup and run

From the workspace root:

```bash
uv sync --all-packages --extra crosshair
cd toy-crosshair
../.venv/bin/python toy_crosshair.py list
../.venv/bin/python toy_crosshair.py diff n_plus_one
../.venv/bin/python toy_crosshair.py diff wrong_missing_default
../.venv/bin/python toy_crosshair.py diff not_in_anti_join --include-out-of-domain
../.venv/bin/python -m unittest discover -s tests -v
```

Each generated CrossHair target accepts typed table rows and parameters. The
harness realizes those inputs at the SQLite boundary, creates a fresh in-memory
database for each adapter, and compares returned values and exceptions. Query
counts are intentionally not compared.

By default, the harness applies each pair's comparison assumptions. Use
`--include-out-of-domain` to search beyond those assumptions, such as NULL keys
for `not_in_anti_join` or negative limits for `limit_top_n`.

## Interpreting results

- `DIFFERENCE_FOUND` is a concrete counterexample from the actual Python/SQLite
  adapters.
- `NO_DIFFERENCES_FOUND` means only that CrossHair's bounded search found no
  witness. It is not a proof of equivalence.
- `UNSUPPORTED`, `UNAVAILABLE`, `TIMED_OUT`, and `ERROR` indicate the search
  could not produce a usable result.

Some rewrites are only equivalent under stated assumptions; for example, the
`not_in_anti_join` pair differs when the blocked-key table contains `NULL`.
SQLite accepts `IN ()`, so `wrong_no_empty_guard` has no observable difference
on that point.
