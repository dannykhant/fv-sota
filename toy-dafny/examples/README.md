# 10 executable Python -> Dafny examples

Each example has a real Python `fnX` / `fnY` pair running against SQLite, a
per-technique Dafny template, a rendered `.dfy` proof artifact, and deterministic
differential cases.

The Python -> Dafny step is a fail-closed transpiler over the actual SQLite
adapters (`transpiler/`). Each example's `fn_x` becomes Dafny `FnX` and `fn_y`
becomes Dafny `FnYCandidate`. No source annotations are required. Unsupported
Python or SQL is reported as `UNSUPPORTED`, not guessed at. This is not a
general Python-to-Dafny translator. The admitted adapter ASTs are pinned in
`transpiler/approved.py`; code changes are rejected pending explicit review.

Test schemas, seeders, cases, and model metadata live in `examples/fixtures/`.
The files `examples/<name>.py` contain only the SQLite implementation pair.
Generated proof lemmas live in sibling `.proofs.dfy` files and are checked with
the model by Dafny.

| Example | KB | Rewrite |
|---|---:|---|
| `n_plus_one` | 2 | one point query per parent -> one `IN` query |
| `query_batching` | 3 | many point lookups -> one scalar batch lookup |
| `predicate_pushdown` | 5 | application filter after SQL filter -> one combined SQL predicate |
| `projection_pushdown` | 6 | filter wide rows then project -> project then filter narrow rows |
| `application_aggregation` | 22 | Python `sum()` -> SQL `SUM()` |
| `exists_in` | 9 | `IN (subquery)` -> `EXISTS` semi-join |
| `not_in_anti_join` | 10 | `NOT IN` -> `NOT EXISTS`, gated on non-NULL keys |
| `or_to_union` | 11 | `p OR q` -> `UNION` of two branches |
| `limit_top_n` | 20 | application slice after sort -> SQL `ORDER BY ... LIMIT` |
| `composite_key_batch_lookup` | 31 | per-pair lookup -> one tuple-`IN` batch |

## Run

From `toy-dafny/`:

```bash
python3 toy_harness.py list
python3 toy_harness.py transpile n_plus_one
python3 toy_harness.py render n_plus_one
python3 toy_harness.py show n_plus_one
python3 toy_harness.py run n_plus_one
python3 toy_harness.py run n_plus_one --differential
python3 toy_harness.py run-all
python3 toy_harness.py run-all --json

# negative proof tests: Dafny must reject incorrect fnY candidates
python3 toy_harness.py list-wrong
python3 toy_harness.py run-wrong-all
```

`run` renders the Dafny artifact and runs the mathematical proof:

```bash
dafny verify --verify-included-files generated/examples/<name>.dfy
```

With `--differential`, it additionally executes every SQLite differential case,
comparing the actual Python `fn_x` and `fn_y` results and query counts. It does
not execute the generated Dafny model and is not part of the proof.

## Status policy

- `PROVED`: Dafny proved `FnX == FnYCandidate` for all modeled inputs.
- `REFUTED`: only with `--differential`, when a safe SQLite case diverges.
- `UNKNOWN`: Dafny failed/timed out; or an optional differential safety case did
  not diverge.
- `UNSUPPORTED`: template/render/transpiler admission failure.

A Dafny assertion failure alone is `UNKNOWN`, not `REFUTED`.

## Wrong fnY examples

`examples/wrong.py` contains three deliberately incorrect N+1 candidates:

- `wrong_missing_default`
- `wrong_drop_empty_groups`
- `wrong_no_empty_guard`

They reuse the correct reference adapter and replace only the Python `fn_y`
adapter. Each wrong adapter passes through the same transpiler and Dafny must
reject its generated candidate model.

```bash
python3 toy_harness.py run-wrong-all
```

Expected:

```text
3/3 wrong candidates rejected with Dafny 4.11.0
```

## Negative safety case

`not_in_anti_join` includes a `blocked` row containing `NULL`. SQLite
`NOT IN (NULL)` returns no rows; `NOT EXISTS` returns every outer row. The
harness requires that case to diverge, exercising the non-NULL precondition that
the Dafny template proves.

## Files

```text
examples/base.py              Example/Case model and renderer
examples/catalog.py           registry of the 10 examples
examples/fixtures/            schemas, seeders, cases, Dafny model metadata
examples/<name>.py            SQLite fn_x/fn_y implementation pair
examples/wrong.py             deliberately incorrect SQLite adapters
transpiler/approved.py        reviewed adapter AST allowlist
transpiler/__init__.py        adapter -> Dafny public API
transpiler/sql.py             supported SELECT/UNION shape parser
transpiler/pyutil.py          fail-closed adapter AST helpers
transpiler/patterns.py        per-pattern adapter validators + emitters
templates/examples/*.dfy.tmpl per-technique Dafny model templates
templates/examples/*.proofs.dfy.tmpl checked proof-sidecar templates
generated/examples/*.dfy      rendered proof artifacts
toy_harness.py                CLI: list/transpile/render/show/run/run-all
tests/test_toy_harness.py     catalog, render, differential, Dafny, CLI tests
tests/test_transpiler.py      adapter/Dafny parity + rejection tests
```
