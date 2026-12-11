// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : application_aggregation
// kb           : 22 APPLICATION_SIDE_AGGREGATION_TO_SQL
// observation  : integer sum of paid order amounts; 0 for an empty set
// source_hash  : aedb260e24de3ac7d35ffcdf8a68cd422a91c9a1be3a248e67b21d479e280c7c
// schema_hash  : 909bff73e0cb90325f80ded49580d1028d0e670a895d27de96f8825534cec055
// template     : application_aggregation v0.1.0
//
// SQL contract:
//   SELECT COALESCE(SUM(amount), 0) FROM orders WHERE status = 'paid'
//
// This template proves that an application-side integer sum over fetched rows
// equals SQL SUM over the projected rows, including the empty-set = 0 case.

include "../../templates/optimizations/PatternLib.dfy"
include "application_aggregation.proofs.dfy"

datatype Row = Row(id: int, amount: int, status: int)

function Paid(r: Row): bool { r.status == 1 }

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

function AppSum(rows: seq<Row>): int
{
  SumBy((r: Row) => r.amount, Filter(Paid, rows))
}

function SqlSum(rows: seq<Row>): int
{
  SumInts(MapSeq((r: Row) => r.amount, Filter(Paid, rows)))
}

function FnX(rows: seq<Row>): int
{
  AppSum(rows)
}

function FnYCandidate(rows: seq<Row>): int
{
  SqlSum(rows)
}

