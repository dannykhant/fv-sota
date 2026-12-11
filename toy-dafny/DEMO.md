# Current Process Demo

This demo shows the current Dafny-only workflow.

There are two separate things:

```text
1. Formal proof      Dafny proves the transpiled models are equivalent.
2. Differential      Optional runtime check against SQLite.
```

The formal proof is the gate. Differential execution is not part of the proof.

## 1. Architecture

```text
examples/n_plus_one.py
  fn_x(conn, params)          SQLite adapter
  fn_y(conn, params)          SQLite adapter
            |
            | fail-closed transpiler (transpiler/)
            v
templates/examples/n_plus_one.dfy.tmpl
            |
            v
generated/examples/n_plus_one.dfy
  function FnX(...)           transpiled from fn_x
  function FnYCandidate(...)  transpiled from fn_y
  lemma FnXEqFnY(...)         mathematical equivalence
            |
            v
dafny verify --verify-included-files
            |
            v
PROVED / UNKNOWN / UNSUPPORTED
```

No annotations are required in the Python source. Test schemas, seeders, cases,
and Dafny configuration are kept under `examples/fixtures/`; the
`examples/<name>.py` files contain the SQLite implementation pair.

Each generated model includes a sibling `.proofs.dfy` sidecar. It contains
checked proof lemmas only; Dafny verifies it together with the generated model.

## 2. Prerequisites

```bash
uv --version
dafny --version
```

Dafny 4.11 is the tested version. `uv` prepares the Python environment; the
harness invokes `dafny` separately.

## 3. List the examples

```bash
uv run toy_harness.py list
```

Example output:

```text
example                       KB technique                          cases negative
--------------------------------------------------------------------------------
n_plus_one                     2 N_PLUS_ONE_QUERY_ELIMINATION           6        0
query_batching                 3 QUERY_BATCHING                         6        0
...
```

## 4. Inspect one example

```bash
uv run toy_harness.py show n_plus_one
```

This prints:

```text
Python DB adapter fnX
Python DB adapter fnY
Transpiled Dafny FnX body       from fn_x
Transpiled Dafny FnYCandidate   from fn_y
Rendered Dafny compatibility product
```

Inspect only the transpiled bodies with:

```bash
uv run toy_harness.py transpile n_plus_one
```

The adapters for `n_plus_one` are:

```python
def fn_x(conn, params):
    result = []
    for parent_id in params["parent_ids"]:
        rows = conn.execute(
            "SELECT id FROM child WHERE parent_id = ? ORDER BY id", ...
        ).fetchall()
        result.append([row[0] for row in rows])
    return result
```

The transpiler turns these into Dafny.

## 5. Run the formal proof

```bash
uv run toy_harness.py run n_plus_one
```

Expected:

```text
PROVED      n_plus_one  (KB 2 N_PLUS_ONE_QUERY_ELIMINATION)
  formal proof : PROVED in 1.27s
  artifact     : .../generated/examples/n_plus_one.dfy
  reason       : Dafny proved FnX == FnYCandidate for all modeled inputs

1/1 examples PROVED with Dafny 4.11.0
```

No unit-test cases are used here.

## 6. What Dafny proves

The generated file contains:

```dafny
function FnX(rows: seq<Row>, ids: seq<int>): seq<seq<int>>
{
  if |ids| == 0 then
    []
  else
    MapSeq((parent_id: int) => ChildrenOf(rows, parent_id), ids)
}

function FnYCandidate(rows: seq<Row>, ids: seq<int>): seq<seq<int>>
{
  if |ids| == 0 then
    []
  else
    LookupAll(BuildMap(Fetch(rows, ids)), ids)
}

lemma FnXEqFnY(rows: seq<Row>, ids: seq<int>)
  ensures FnX(rows, ids) == FnYCandidate(rows, ids)
```

The mathematical statement is:

```text
for all rows and all ids:
    FnX(rows, ids) == FnYCandidate(rows, ids)
```

Dafny/Z3 checks this for all modeled inputs, not for selected test cases.

## 7. Run all 10 examples

```bash
uv run toy_harness.py run-all
```

Expected:

```text
10/10 examples PROVED with Dafny 4.11.0
```

JSON output:

```bash
uv run toy_harness.py run-all --json
```

## 8. Optional differential check

This is **not** part of the proof.

```bash
uv run toy_harness.py run n_plus_one --differential
```

Expected:

```text
PROVED      n_plus_one
  formal proof : PROVED in 1.15s
  differential : 6/6 safe
    ok empty_inputs                       queries 0 vs 0
    ok single_parent                      queries 1 vs 1
    ok empty_groups_and_missing_parents   queries 3 vs 1
    ok ids_order_and_table_order_differ   queries 2 vs 1
    ok duplicate_requested_ids            queries 3 vs 1
    ok rows_outside_requested_ids         queries 2 vs 1
```

What this checks:

```text
same SQLite database
same input
    ↓
run Python fn_x → result A, queries N
run Python fn_y → result B, queries M
    ↓
check A == B
```

The query counts show the optimization:

```text
3 point queries → 1 batched query
```

Why it is optional:

```text
Dafny proves equivalence of the transpiled models.
SQLite differential tests compare the Python adapters to each other.
They do not execute the generated model; source-to-model correspondence
remains a trusted translation obligation.
```

## 9. Status meanings

| Status | Meaning |
|---|---|
| `PROVED` | Dafny proved `FnX == FnYCandidate` for all modeled inputs |
| `REFUTED` | only with `--differential`, a safe SQLite case diverged |
| `UNKNOWN` | Dafny failed/timed out, or an optional safety case did not diverge |
| `UNSUPPORTED` | Adapter AST is not admitted, or template/render failed |

A Dafny failure is `UNKNOWN`, not `REFUTED`.

## 10. Verify the 31-technique suite

```bash
uv run run_optimization_templates.py
```

Expected:

```text
31/31 templates verified with Dafny 4.11.0
```

This is the broader compatibility suite for all techniques in
`query_rewrite_methods.md`.

## 11. Run tests

```bash
make verify
make test
```

or:

```bash
uv run python -m unittest discover -s tests -v
```

## 12. What is proved

- The transpiled reference model `FnX`.
- The transpiled candidate model `FnYCandidate`.
- `FnX == FnYCandidate` for all modeled inputs.

## 13. What is not proved

- SQLite/Postgres/MySQL execution semantics.
- That the transpiled model matches all real database behavior.
- Driver limits, transactions, locking, collation.
- General Python-to-Dafny translation.

The optional `--differential` check compares the actual Python/SQLite adapters
on selected cases. It does not check the generated model and is not proof.

## 14. Wrong fnY examples

The harness also has deliberately incorrect candidates. These are **negative
proof tests**: Dafny must reject them.

```bash
uv run toy_harness.py list-wrong
uv run toy_harness.py run-wrong-all
```

Example output:

```text
REJECTED           wrong_missing_default
  description : Missing parents are indexed instead of defaulting to [].
  expected    : Dafny rejects the map lookup because the key may be missing.
  dafny       : rejected in 1.27s
  error       : wrong_missing_default.dfy(76,32): Error: element might not be in domain
  reason      : Dafny rejected the incorrect candidate

...

3/3 wrong candidates rejected with Dafny 4.11.0
```

The three wrong N+1 candidates are:

| Wrong candidate | Mistake |
|---|---|
| `wrong_missing_default` | indexes missing parents instead of returning `[]` |
| `wrong_drop_empty_groups` | drops empty/missing groups |
| `wrong_no_empty_guard` | removes the empty-id guard before `Fetch` |

These are deliberately wrong Python adapters; they pass through the transpiler,
and Dafny rejects the resulting equivalence claim.

```text
correct fnY   → PROVED
wrong fnY     → REJECTED
```
