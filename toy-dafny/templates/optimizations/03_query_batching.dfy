// KB 03: QUERY_BATCHING
// Shape: N single-key operations become one batch operation.
// Proves both result equivalence and the database-call count reduction.
// The cost model is a sequence of logical calls, independent of the driver.
include "PatternLib.dfy"

datatype Row = Row(key: int, value: int)

datatype Call =
  | PointCall(int)
  | Batch(seq<int>)

function Point(rows: set<Row>, k: int): set<Row>
{
  set r | r in rows && r.key == k :: r
}

function FnX(rows: set<Row>, keys: seq<int>): set<Row>
  decreases |keys|
{
  if |keys| == 0 then {}
  else Point(rows, keys[0]) + FnX(rows, keys[1..])
}

function FnY(rows: set<Row>, keys: seq<int>): set<Row>
{
  set r | r in rows && InSeq(r.key, keys) :: r
}

lemma FnXEqFnY(rows: set<Row>, keys: seq<int>)
  ensures FnX(rows, keys) == FnY(rows, keys)
  decreases |keys|
{
  if |keys| == 0 {
  } else {
    FnXEqFnY(rows, keys[1..]);
  }
}

function CallsX(keys: seq<int>): seq<Call>
{
  MapSeq(k => PointCall(k), keys)
}

function CallsY(keys: seq<int>): seq<Call>
{
  if |keys| == 0 then [] else [Batch(keys)]
}

lemma BatchReducesCalls(keys: seq<int>)
  ensures |CallsY(keys)| <= |CallsX(keys)|
{
  MapSeqLength(k => PointCall(k), keys);
}
