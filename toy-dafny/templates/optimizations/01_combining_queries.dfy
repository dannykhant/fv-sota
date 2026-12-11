// KB 01: COMBINING_QUERIES
// Shape: N point lookups are combined into one set-oriented lookup.
// Semantic domain: sets of rows (order/duplicates are deliberately abstracted;
// see README caveats). Proves the combined query returns exactly the union of
// the per-key point-query results.
include "PatternLib.dfy"

datatype Row = Row(key: int, value: int)

function Point(rows: set<Row>, k: int): set<Row>
{
  set r | r in rows && r.key == k :: r
}

// Reference: one point query per requested key, unioned by the application.
function FnX(rows: set<Row>, keys: seq<int>): set<Row>
  decreases |keys|
{
  if |keys| == 0 then
    {}
  else
    Point(rows, keys[0]) + FnX(rows, keys[1..])
}

// Candidate: one set-oriented query `WHERE key IN (...)`.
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

method SmokeTest() {
  var rows := {Row(1, 10), Row(1, 11), Row(2, 20)};
  var keys := [1, 2, 3];
  FnXEqFnY(rows, keys);
  expect FnX(rows, keys) == FnY(rows, keys);
}
