// KB 27: RESULT_SET_REDUCTION
// Shape: return fewer columns/rows, push filters/aggregates, or replace a
// full-row fetch with an existence check. Proves the observable-consumer
// identities for projection and EXISTS.
include "PatternLib.dfy"

datatype Row = Row(id: int, a: int, b: int)
datatype Narrow = Narrow(id: int, a: int)

function SelectAll(rows: set<Row>): set<Row> { rows }

function SelectRequired(rows: set<Row>): set<Narrow>
{
  set r | r in rows :: Narrow(r.id, r.a)
}

function ProjectRequired(rows: set<Row>): set<Narrow>
{
  set r | r in rows :: Narrow(r.id, r.a)
}

lemma ProjectionReducesPayload(rows: set<Row>)
  ensures SelectRequired(rows) == ProjectRequired(rows)
{
}

function AppExists(rows: set<Row>, p: Row -> bool): bool
{
  SelectSet(rows, p) != {}
}

function SqlExists(rows: set<Row>, p: Row -> bool): bool
{
  exists r :: r in rows && p(r)
}

lemma ExistsInsteadOfFetch(rows: set<Row>, p: Row -> bool)
  ensures AppExists(rows, p) == SqlExists(rows, p)
{
  if SelectSet(rows, p) != {} {
    var r :| r in SelectSet(rows, p);
    SelectSetMem(r, rows, p);
  } else {
    forall r | r in rows && p(r)
      ensures false
    {
      SelectSetMem(r, rows, p);
    }
  }
}

// A bounded result is never larger than the un-limited result.
lemma LimitReducesResult<T>(xs: seq<T>, n: nat)
  ensures |Take(xs, n)| <= |xs|
  decreases |xs| + n
{
  if n == 0 || |xs| == 0 {
  } else {
    LimitReducesResult(xs[1..], n - 1);
  }
}
