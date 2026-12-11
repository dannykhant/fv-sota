# Dafny templates for every query-rewrite technique

This directory contains **one verified Dafny pattern template per technique** in
[`query_rewrite_methods.md`](../../query_rewrite_methods.md), plus a shared
`PatternLib.dfy` and a machine-readable `registry.json`.

The point is a feasibility gate before Adco integration:

- can the rewrite be expressed as a Dafny theorem?
- which semantic preconditions must be checked?
- does Dafny 4.11 verify the proof shape in reasonable time?
- which techniques are *not* pure result-equivalence problems?

These files are **concrete compatibility fixtures**. The executable example
suite extracts both reference and candidate bodies into per-technique templates such as
[`n_plus_one.dfy.tmpl`](../examples/n_plus_one.dfy.tmpl) via `toy_harness.py`.

## Run

From `toy-dafny/`:

```bash
python3 run_optimization_templates.py
python3 run_optimization_templates.py --json
python3 run_optimization_templates.py --only 10,11,31
python3 run_optimization_templates.py --list
```

The runner calls:

```bash
dafny verify --verify-included-files <template>.dfy
```

`--verify-included-files` is intentional: the shared lemmas in `PatternLib.dfy`
must be verified, not treated as axioms.

Current result on this machine:

```text
Dafny 4.11.0
31/31 templates verified
```

## Compatibility matrix

| KB | Technique | Proof shape | Status |
|---:|---|---|---|
| 1 | COMBINING_QUERIES | set equivalence | PROVED |
| 2 | N_PLUS_ONE_QUERY_ELIMINATION | ordered sequence equivalence | PROVED |
| 3 | QUERY_BATCHING | set equivalence + call count | PROVED |
| 4 | REDUNDANT_QUERY_ELIMINATION | set equivalence + call count | PROVED with state-stability assumption |
| 5 | PREDICATE_PUSHDOWN | set equivalence | PROVED with pure/NULL-free assumption |
| 6 | PROJECTION_PUSHDOWN | set equivalence | PROVED with unused-column assumption |
| 7 | APPLICATION_LOGIC_PUSHDOWN | bag/sequence equivalence | PROVED with SQL/application semantics assumption |
| 8 | SUBQUERY_REWRITE | set equivalence | PROVED with DISTINCT/unique-key assumption |
| 9 | EXISTS_AND_IN_REWRITE | set equivalence | PROVED with non-NULL key assumption |
| 10 | NOT_IN_TO_ANTI_JOIN | NULL-aware equivalence + counterexample | PROVED only under non-NULL precondition |
| 11 | OR_TO_UNION | multiset + set equivalence | PROVED with disjoint-branch assumption |
| 12 | UNION_OPTIMIZATION | set equivalence + counterexample | PROVED; bag safety needs disjointness |
| 13 | CTE_OPTIMIZATION | set equivalence | PROVED |
| 14 | JOIN_ORDER_OPTIMIZATION | set equivalence | PROVED at row-set level |
| 15 | JOIN_TYPE_OPTIMIZATION | set equivalence | PROVED with existence/outer-join preconditions |
| 16 | JOIN_ELIMINATION | set equivalence + counterexample | PROVED with total/unique FK |
| 17 | PRE_AGGREGATION_BEFORE_JOIN | sequence/aggregate equivalence | PROVED per group under additive aggregate |
| 18 | SARGABILITY_OPTIMIZATION | predicate equivalence | PROVED with exact range equivalence |
| 19 | SELECT_STAR_ELIMINATION | set equivalence | PROVED with unobservable-column assumption |
| 20 | LIMIT_AND_TOP_N_PUSHDOWN | sequence equivalence + counterexample | PROVED with total-order assumption |
| 21 | REDUNDANT_OPERATION_ELIMINATION | set/sequence equivalence | PROVED with observability assumptions |
| 22 | APPLICATION_SIDE_AGGREGATION_TO_SQL | sequence/aggregate equivalence | PROVED for integer SUM |
| 23 | APPLICATION_SIDE_SORTING_TO_SQL | sort properties + equivalence | PROVED for total numeric key |
| 24 | ROUND_TRIP_REDUCTION | call count + set equivalence | COST+EQUIVALENCE PROVED |
| 25 | INDEPENDENT_QUERY_PARALLELISM | latency + result equivalence | PROVED for independent, non-negative-latency calls |
| 26 | LOOP_TO_SET_OPERATION | set equivalence + call count | PROVED with side-effect assumptions |
| 27 | RESULT_SET_REDUCTION | set/sequence equivalence | PROVED with consumer assumptions |
| 28 | SQL_SEMANTIC_SAFETY | safety-gate contract | POLICY PROVED |
| 29 | OPTIMIZATION_SELECTION | selection soundness | POLICY PROVED |
| 30 | VERIFICATION | status-gate soundness | POLICY PROVED |
| 31 | COMPOSITE_KEY_BATCH_LOOKUP | ordered sequence equivalence | PROVED |

## Dafny features exercised

- set/multiset/sequence models and comprehensions;
- recursive functions with `decreases` and induction lemmas;
- quantified `forall`/`exists` predicates;
- algebraic datatypes and pattern matching (`Val`, `Key`, `Status`, `MaybeC`);
- maps keyed by a composite datatype (`map<Key, seq<int>>`);
- higher-order predicates/function parameters;
- `calc` proofs for concrete counterexamples;
- pure cost/latency/decision functions.

No external Dafny libraries are required. Each template verifies in about one
second on the tested machine.

## What Dafny handled well

- **Set-level rewrites are cheap and automatic.** Combining queries, predicate
  pushdown, projection, CTE inlining, join reordering, EXISTS/IN, and join
  elimination verify with very small proofs.
- **Ordered results are expressible.** The N+1 and composite-key templates prove
  exact ordered-list equivalence with sequence induction.
- **NULL semantics are expressible.** Template 10 models `NULL` and three-valued
  logic explicitly and verifies a concrete case where `NOT IN` and `NOT EXISTS`
  differ.
- **Cost claims are expressible.** Query-call counts, round trips, and parallel
  latency are pure functions; Dafny proves the reductions without modeling the
  driver.
- **Counterexamples are useful.** Several templates prove that a rewrite is
  *wrong* without its precondition (`NOT IN` with NULL, `UNION ALL` with
  duplicates, LIMIT below a filter, join elimination without matching rows).

## Where Dafny needs explicit modeling

- **Bag semantics.** SQL is multiset-valued. Where duplicate multiplicity
  matters, the template uses `multiset`, sets, or ordered sequences with explicit
  preconditions. `UNION ALL` is compared as a multiset, not a sequence, because
  SQL does not preserve row order across branches.
- **NULL / three-valued logic.** Do not use plain `int` rows for NULL-sensitive
  rewrites. Template 10 shows the required `Val = Null | Int(...)` model.
- **Ordering.** Dafny can prove prefix/sort properties, but a total order and
  tie-break rule must be part of the model. `ORDER BY` ties and collation are
  not proved here.
- **Aggregation.** Additivity and empty-set behavior are explicit. Templates 17
  and 22 use integer sums; numeric precision, `NULL`, and empty-set differences
  still need differential tests.
- **Outer joins.** A left join is modeled as present/absent pairs and becomes an
  inner join only under an explicit totality assumption (template 15).
- **Transactions and concurrency.** Dafny proves the pure function/result model,
  not driver, connection, locking, or transaction behavior. Those remain
  differential/integration obligations.

## The three non-relational techniques

KB 28-30 are process/decision techniques, not SQL rewrites:

- **28 SQL_SEMANTIC_SAFETY** proves an acceptance gate: `Accept` implies every
  safety check plus equivalence/differential evidence.
- **29 OPTIMIZATION_SELECTION** proves a selected candidate is safe and in the
  candidate set; `NoCandidate` implies no safe candidate exists.
- **30 VERIFICATION** proves the status mapping: `PROVED` implies observed
  equality, `REFUTED` carries a concrete difference, and `UNKNOWN` is never
  reported as `REFUTED`.

They are still valuable to model in Dafny because they test the Adco decision
contract, but they must not be mistaken for proofs of the underlying SQL
rewrite. The per-technique templates supply those.

## Suggested Adco integration shape

1. Extract the original and optimized query/application operations and schema
   facts.
2. Select the template via `registry.json` and populate its parameters.
3. Render the extracted reference/candidate bodies into the template, as `toy_harness.py` does for
   the executable N+1 example.
4. Run the same `dafny verify --verify-included-files` gate.
5. Run the differential sandbox check for model fidelity (ordering, NULL,
   duplicates, driver limits).
6. Map the result to `PROVED` / `UNKNOWN` / `REFUTED` / `UNSUPPORTED` using the
   template 30 contract.

## Files

```text
PatternLib.dfy                              shared sequence/set/DISTINCT lemmas
registry.json                              KB id -> file, proof kind, assumptions
01_combining_queries.dfy                   ...
...
31_composite_key_batch_lookup.dfy
```

`02_n_plus_one_query_elimination.dfy` is self-contained and follows the same
shape as the other templates. The executable `n_plus_one` example in
`examples/` renders the same proof shape from its own template.
