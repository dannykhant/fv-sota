// KB 24: ROUND_TRIP_REDUCTION
// Shape: reduce network interactions by combining queries, batching, removing
// N+1 calls, or replacing dependent queries with one set-oriented statement.
// Proves the call-count reduction and the result equivalence for the combined
// lookup form. Transaction-boundary changes remain a separate risk.
include "PatternLib.dfy"

datatype Row = Row(key: int, value: int)
datatype Op = PointCall(int) | BatchCall(seq<int>)

function Point(rows: set<Row>, k: int): set<Row>
{
  set r | r in rows && r.key == k :: r
}

function FnX(rows: set<Row>, keys: seq<int>): set<Row>
  decreases |keys|
{
  if |keys| == 0 then {} else Point(rows, keys[0]) + FnX(rows, keys[1..])
}

function FnY(rows: set<Row>, keys: seq<int>): set<Row>
{
  set r | r in rows && InSeq(r.key, keys) :: r
}

lemma SameResult(rows: set<Row>, keys: seq<int>)
  ensures FnX(rows, keys) == FnY(rows, keys)
  decreases |keys|
{
  if |keys| == 0 {
  } else {
    SameResult(rows, keys[1..]);
  }
}

function OpsX(keys: seq<int>): seq<Op> { MapSeq((k: int) => PointCall(k), keys) }
function OpsY(keys: seq<int>): seq<Op> { if |keys| == 0 then [] else [BatchCall(keys)] }

function RoundTripsX(keys: seq<int>): nat { |OpsX(keys)| }
function RoundTripsY(keys: seq<int>): nat { |OpsY(keys)| }

lemma FewerRoundTrips(keys: seq<int>)
  ensures RoundTripsY(keys) <= RoundTripsX(keys)
  ensures |keys| > 0 ==> RoundTripsY(keys) == 1
{
  MapSeqLength((k: int) => PointCall(k), keys);
}
