// KB 05: PREDICATE_PUSHDOWN
// Shape: a predicate applied above a filter/join is moved next to the scan.
// Proves filter composition equivalence and pre-join filtering equivalence.
// The model assumes predicates are pure and NULL-free; NULL/3VL and outer-join
// behavior are explicit non-goals (see 10 and 28 for the NULL-aware templates).
include "PatternLib.dfy"

datatype Row = Row(id: int, flag: bool)

function Select(rows: set<Row>, p: Row -> bool): set<Row>
{
  set r | r in rows && p(r) :: r
}

lemma FilterComposition(rows: set<Row>, p: Row -> bool, q: Row -> bool)
  ensures Select(Select(rows, p), q) == Select(Select(rows, q), p)
  ensures Select(Select(rows, p), q) == Select(rows, r => p(r) && q(r))
{
}

// A join for which the pushed predicate only depends on the left input.
function Join(left: set<Row>, right: set<Row>, on: (Row, Row) -> bool): set<(Row, Row)>
{
  set l, r | l in left && r in right && on(l, r) :: (l, r)
}

function PostFilterJoin(left: set<Row>, right: set<Row>, on: (Row, Row) -> bool, p: Row -> bool): set<(Row, Row)>
{
  set x | x in Join(left, right, on) && p(x.0) :: x
}

function PreFilterJoin(left: set<Row>, right: set<Row>, on: (Row, Row) -> bool, p: Row -> bool): set<(Row, Row)>
{
  Join(Select(left, p), right, on)
}

lemma PushBeforeJoin(left: set<Row>, right: set<Row>, on: (Row, Row) -> bool, p: Row -> bool)
  ensures PostFilterJoin(left, right, on, p) == PreFilterJoin(left, right, on, p)
{
}
