// KB 22: APPLICATION_SIDE_AGGREGATION_TO_SQL
// Shape: Python `sum()` over fetched rows becomes SQL `SUM()`.
// Proves the application fold over rows equals the SQL aggregate over the
// projected amounts. Empty input returns 0 on both sides.
// Numeric precision/empty-set/NULL semantics remain explicit risks outside this
// integer model.
include "PatternLib.dfy"

datatype Row = Row(id: int, amount: int)

function SumInts(xs: seq<int>): int
  decreases |xs|
{
  if |xs| == 0 then 0 else xs[0] + SumInts(xs[1..])
}

function SumBy<T>(f: T -> int, xs: seq<T>): int
  decreases |xs|
{
  if |xs| == 0 then 0 else f(xs[0]) + SumBy(f, xs[1..])
}

function AppSum(rows: seq<Row>, p: Row -> bool): int
{
  SumBy((r: Row) => r.amount, Filter(p, rows))
}

function SqlSum(rows: seq<Row>, p: Row -> bool): int
{
  SumInts(MapSeq((r: Row) => r.amount, Filter(p, rows)))
}

lemma SumByEqSumInts<T>(f: T -> int, xs: seq<T>)
  ensures SumBy(f, xs) == SumInts(MapSeq(f, xs))
  decreases |xs|
{
  if |xs| > 0 {
    SumByEqSumInts(f, xs[1..]);
  }
}

lemma AppAggregationEqSql(rows: seq<Row>, p: Row -> bool)
  ensures AppSum(rows, p) == SqlSum(rows, p)
{
  SumByEqSumInts((r: Row) => r.amount, Filter(p, rows));
}
