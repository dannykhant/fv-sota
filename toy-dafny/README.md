# toy-dafny: rewrite verification harness

A toy harness for testing whether Dafny can verify database-query rewrites before
those patterns go into Adco. See [`DEMO.md`](DEMO.md) for a step-by-step demo of
the current process.

It has two layers:

1. **31-technique compatibility suite** — one concrete Dafny proof per technique
   in [`query_rewrite_methods.md`](query_rewrite_methods.md).
2. **10 executable examples** — real Python `fnX` / `fnY` SQLite adapters
   transpiled directly into Dafny per-technique templates, verified, and
   checked differentially.

## Quick start

```bash
# 10 Python examples -> Dafny proof -> SQLite differential result
python3 toy_harness.py list
python3 toy_harness.py transpile n_plus_one
python3 toy_harness.py run n_plus_one
python3 toy_harness.py run n_plus_one --differential
python3 toy_harness.py run-all
python3 toy_harness.py run-all --json

# deliberately incorrect fnY candidates: Dafny must reject them
python3 toy_harness.py list-wrong
python3 toy_harness.py run-wrong-all

# 31 Dafny compatibility templates
python3 run_optimization_templates.py
python3 run_optimization_templates.py --list

# all tests
../.venv/bin/python -m unittest discover -s tests -v

# equivalent make targets
make verify
make test
```

Expected:

```text
10/10 examples PROVED with Dafny 4.11.0
31/31 templates verified with Dafny 4.11.0
```

## Executable examples

See [`examples/README.md`](examples/README.md) for the full list. The 10 examples
cover N+1 elimination, batching, predicate/projection pushdown, aggregation,
EXISTS/IN, `NOT IN` to anti-join, OR to UNION, Top-N, and composite-key batching.

Each example has:

- a real SQLite schema and seed data;
- a Python DB adapter `fn_x` and `fn_y`;
- a fail-closed transpiler converting the adapter pair into Dafny model bodies;
- a checked `.proofs.dfy` sidecar containing proof lemmas, separate from the
  generated model;
- test schemas, seeders, cases, and model metadata under `examples/fixtures/`;
- deterministic differential cases, including query counts;
- a per-technique template in `templates/examples/`;
- a rendered compatibility product in `generated/examples/`;
- Dafny verification and SQLite differential validation.

The Python -> Dafny step is a deterministic transpiler over the actual SQLite
adapters. `fn_x` becomes Dafny `FnX`; `fn_y` becomes Dafny `FnYCandidate`.
No source annotations are required. Unsupported Python or SQL is reported as
`UNSUPPORTED`, not guessed at. It is not a general Python-to-Dafny
translator: each rewrite pattern has an explicit handler, and anything outside
those handlers is rejected.

The initial admitted functions are pinned by complete AST fingerprints in
`transpiler/approved.py`. An edit to an adapter is rejected until its lowering
is reviewed and explicitly admitted. This is intentionally conservative; the
fingerprints are an admission guard, not a proof of translator correctness.

The generated file is a Dafny compatibility product:

```dafny
function FnX(...) { ... }          // transpiled from fn_x
function FnYCandidate(...) { ... } // transpiled from fn_y

lemma FnXEqFnY(...)
  ensures FnX(...) == FnYCandidate(...)
```

The optional SQLite run compares the Python adapters to each other on selected
inputs and records query counts. It does not execute the generated Dafny model.

CLI:

```bash
python3 toy_harness.py list
python3 toy_harness.py transpile n_plus_one
python3 toy_harness.py render n_plus_one
python3 toy_harness.py render-all
python3 toy_harness.py show n_plus_one     # adapters + transpiled Dafny + proof
python3 toy_harness.py run n_plus_one
python3 toy_harness.py run-all
```

`show` is useful for inspecting the full conversion:

```text
Python DB adapter fnX / fnY
transpiled Dafny FnX / FnYCandidate
rendered Dafny compatibility product
```

```bash
python3 toy_harness.py show n_plus_one
```

## Wrong fnY examples

The harness also contains deliberately incorrect candidate implementations.
These are negative proof tests: Dafny must reject them.

```bash
python3 toy_harness.py list-wrong
python3 toy_harness.py run-wrong-all
```

The three N+1 wrong candidates are:

| Wrong candidate | Mistake |
|---|---|
| `wrong_missing_default` | indexes missing parents instead of returning `[]` |
| `wrong_drop_empty_groups` | drops empty/missing groups |
| `wrong_no_empty_guard` | removes the empty-id guard before `Fetch` |

Expected:

```text
3/3 wrong candidates rejected with Dafny 4.11.0
```

These incorrect Python adapters are transpiled too. Dafny rejects the generated
candidate models; no incorrect helper model is hand-inserted into a template.

## 31-technique compatibility suite

`templates/optimizations/` contains one verified Dafny template per KB technique,
plus `PatternLib.dfy` and `registry.json`. See
[`templates/optimizations/README.md`](templates/optimizations/README.md) for the
compatibility matrix, assumptions, and caveats.

The suite covers set/bag/ordered semantics, NULL three-valued logic, cost models,
and selection/verification policy gates. Several templates also verify
counterexamples showing why unsafe rewrites are rejected.

## Status policy

- `PROVED` — Dafny proved `FnX == FnYCandidate` for all modeled inputs.
- `REFUTED` — only when `--differential` is enabled and a safe SQLite case
  diverges.
- `UNKNOWN` — Dafny failed or timed out; or an optional differential safety case
  did not diverge.
- `UNSUPPORTED` — template/render/transpiler admission failure.

The default command is the Dafny proof of the generated models. Differential
execution is a separate finite comparison of the two Python/SQLite adapters:

```bash
python3 toy_harness.py run n_plus_one --differential
```

A Dafny assertion failure alone is `UNKNOWN`, not `REFUTED`. Only a concrete
differential witness is `REFUTED`.

## Design notes

- Dafny only. There is no Veripy, Lean, or other backend dependency.
- No annotations are required in Python source.
- `fn_x` is the reference implementation; `fn_y` is the candidate. The
  transpiler converts both adapters into Dafny.
- Transpilation is deterministic and limited to the documented patterns.
- Anything outside the subset is `UNSUPPORTED`, not silently approximated.
- Each generated `.dfy` includes a sibling `.proofs.dfy` sidecar. The sidecar
  admits proved lemmas only; it cannot provide or replace `FnX` /
  `FnYCandidate`.

## What is proved

- Relative equivalence of the transpiled candidate `fn_y` and the transpiled
  reference `fn_x` for the modeled observation.
- Ordered sequence equivalence where ordering is observable (N+1, composite-key
  batching, predicate filters, Top-N).
- Set/bag equivalence where duplicates/order are abstracted or explicitly
  constrained.
- NULL-aware equivalence for `NOT IN` to anti-join, gated on non-NULL keys.
- Cost reductions for batching/round trips and parallel latency.
- Policy soundness for selection, safety gates, and verification status mapping.

## What is not proved here

- Actual SQLite/Postgres/MySQL execution semantics.
- Connection, driver, transaction, and row-materialization behavior itself;
  the differential run compares the Python adapters to each other, not against
  the generated Dafny model.
- Driver parameter limits, chunking, collation, and transaction/locking behavior.
- A mechanized end-to-end theorem that the transpiled model matches the Python
  adapter or SQLite. The reviewed AST allowlist prevents unreviewed adapter
  changes from being accepted, but does not prove the lowering correct.
- That `fn_x` itself is the intended application behavior.
- General Python-to-Dafny translation.

That correspondence remains a trusted translation obligation. The current
SQLite differential tests only compare `fn_x` and `fn_y` on selected cases;
they are not model-fidelity checks or proofs.

## Layout

```text
examples/                         10 executable fnX/fnY examples
  base.py                         Example/Case model + renderer
  catalog.py                      registry of examples
  <name>.py                       SQLite fn_x/fn_y implementation pair
  fixtures/                       schemas, seeders, cases, Dafny metadata
  wrong.py                        deliberately incorrect SQLite adapters
transpiler/                       adapter -> Dafny transpiler (source of truth)
  approved.py                     reviewed AST allowlist
  sql.py                          supported SELECT/UNION shape parser
  pyutil.py                       fail-closed adapter AST helpers
  patterns.py                     per-pattern adapter validators + emitters
templates/examples/*.dfy.tmpl      per-technique Dafny model templates
templates/examples/*.proofs.dfy.tmpl checked proof-sidecar templates
generated/examples/*.dfy           rendered proof artifacts
toy_harness.py                    render/show/run CLI
run_optimization_templates.py     verify the 31 compatibility templates
templates/optimizations/          31 KB technique fixtures
  PatternLib.dfy                  shared Dafny lemmas
  registry.json                   KB id -> template, status, assumptions
tests/                            catalog, render, differential, Dafny, CLI tests
```

## Dafny install

Dafny 4.11 is enough. If `dafny` is not installed:

```bash
# macOS arm64 (adjust the URL for your platform)
curl -L -o /tmp/dafny.zip \
  https://github.com/dafny-lang/dafny/releases/download/v4.11.0/dafny-4.11.0-arm64-macos-13.zip
unzip -q /tmp/dafny.zip -d /tmp/dafny
chmod +x /tmp/dafny/dafny/dafny /tmp/dafny/dafny/z3
export PATH="/tmp/dafny/dafny:$PATH"
dafny --version
```

The harness uses `dafny verify --verify-included-files`, so shared lemmas in
`PatternLib.dfy` are verified rather than treated as axioms.

## Adco mapping

1. Extract the original operation, candidate operation, schema facts, and
   required preconditions.
2. Select the template via `registry.json` or the example catalog.
3. Transpile both Python adapters into Dafny bodies as `FnX` and `FnYCandidate`.
4. Render them into the Dafny template as `FnX` and `FnYCandidate`.
5. Run `dafny verify --verify-included-files`.
6. Optionally run the SQLite differential gate for model fidelity (ordering,
   NULL, duplicates, query counts).
7. Map the result to `PROVED` / `UNKNOWN` / `REFUTED` / `UNSUPPORTED`.
8. Treat a Dafny failure as `UNKNOWN` unless a differential witness refutes it.
