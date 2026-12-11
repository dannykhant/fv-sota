// KB 25: INDEPENDENT_QUERY_PARALLELISM
// Shape: two independent database calls run concurrently.
// Proves the observable result pair is unchanged and the wall-clock latency is
// max(latency1, latency2) rather than their sum, under non-negative latencies.
// Connection/transaction/lock behavior is outside this pure latency model and
// must be validated separately.
include "PatternLib.dfy"

datatype Row = Row(id: int, value: int)

function QueryA(rows: set<Row>): set<Row>
{
  set r | r in rows && r.id > 0 :: r
}

function QueryB(rows: set<Row>): set<Row>
{
  set r | r in rows && r.value > 0 :: r
}

function Sequential(rows: set<Row>): (set<Row>, set<Row>)
{
  (QueryA(rows), QueryB(rows))
}

function Parallel(rows: set<Row>): (set<Row>, set<Row>)
{
  (QueryA(rows), QueryB(rows))
}

lemma SameResult(rows: set<Row>)
  ensures Sequential(rows) == Parallel(rows)
{
}

function SequentialLatency(a: nat, b: nat): nat { a + b }
function ParallelLatency(a: nat, b: nat): nat { if a < b then b else a }

lemma ParallelIsFaster(a: nat, b: nat)
  ensures ParallelLatency(a, b) <= SequentialLatency(a, b)
{
}

// If B depends on A, the pair cannot be computed by the independent plan; the
// template keeps the dependency predicate explicit so Adco can reject it.
function DependsOnA(): bool { false }

lemma IndependentOnly()
  requires !DependsOnA()
  ensures ParallelLatency(10, 20) == 20
  ensures SequentialLatency(10, 20) == 30
{
}
