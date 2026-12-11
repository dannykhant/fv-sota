// KB 04: REDUNDANT_QUERY_ELIMINATION
// Shape: an application repeats an identical lookup (or issues a query whose
// value is never consumed). The rewrite reuses the first result / drops it.
// Proves observable-result equivalence and the call-count decrease.
// NOTE: the model assumes the database state is unchanged between the calls;
// that is the explicit transaction/consistency precondition for this rewrite.
include "PatternLib.dfy"

datatype Row = Row(key: int, value: int)
datatype Call = LookupCall(int)

function Lookup(rows: set<Row>, k: int): set<Row>
{
  set r | r in rows && r.key == k :: r
}

// Reference: issue the same lookup twice, consume the first result.
function FnX(rows: set<Row>, k: int): set<Row>
{
  var first := Lookup(rows, k);
  var second := Lookup(rows, k);
  first
}

// Candidate: issue it once.
function FnY(rows: set<Row>, k: int): set<Row>
{
  Lookup(rows, k)
}

lemma FnXEqFnY(rows: set<Row>, k: int)
  ensures FnX(rows, k) == FnY(rows, k)
{
}

// Reference: a lookup whose value is discarded.
function FnXUnused(rows: set<Row>): set<Row>
{
  var q := Lookup(rows, 0);
  {}
}

// Candidate: the query is removed entirely.
function FnYUnused(rows: set<Row>): set<Row>
{
  {}
}

lemma UnusedEq(rows: set<Row>)
  ensures FnXUnused(rows) == FnYUnused(rows)
{
}

function CallsX(k: int): seq<Call> { [LookupCall(k), LookupCall(k)] }
function CallsY(k: int): seq<Call> { [LookupCall(k)] }
function CallsUnusedX(): seq<Call> { [LookupCall(0)] }
function CallsUnusedY(): seq<Call> { [] }

lemma EliminatesCalls(k: int)
  ensures |CallsY(k)| <= |CallsX(k)|
  ensures |CallsUnusedY()| <= |CallsUnusedX()|
{
}
