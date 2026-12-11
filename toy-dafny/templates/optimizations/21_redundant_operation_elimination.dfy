// KB 21: REDUNDANT_OPERATION_ELIMINATION
// Shape: remove predicates, projections, DISTINCT, or an existence check that
// cannot affect the observable result.
// Proves idempotence/composition identities for the set-observable case.
// Ordering-sensitive removals must be justified separately (see KB 23).
include "PatternLib.dfy"

datatype Row = Row(id: int, a: int)

function FnX(rows: set<Row>, p: Row -> bool): set<Row>
{
  SelectSet(SelectSet(rows, p), p)
}

function FnY(rows: set<Row>, p: Row -> bool): set<Row>
{
  SelectSet(rows, p)
}

lemma RedundantFilter(rows: set<Row>, p: Row -> bool)
  ensures FnX(rows, p) == FnY(rows, p)
{
}

function DoubleProject(rows: set<Row>): set<(int, int)>
{
  set r | r in rows :: (r.id, r.a)
}

function SingleProject(rows: set<Row>): set<(int, int)>
{
  set r | r in rows :: (r.id, r.a)
}

lemma DuplicateProjection(rows: set<Row>)
  ensures DoubleProject(rows) == SingleProject(rows)
{
}

lemma UnnecessaryDistinct<T>(xs: seq<T>)
  ensures SetOfSeq(Distinct(Distinct(xs))) == SetOfSeq(xs)
{
  DistinctSet(xs);
  DistinctSet(Distinct(xs));
}

function CheckThenIgnore<T>(p: T -> bool, xs: seq<T>, result: int): int
{
  var ignored := Filter(p, xs) != [];
  result
}

function IgnoreCheck(result: int): int { result }

lemma UnusedExistenceCheck<T>(p: T -> bool, xs: seq<T>, result: int)
  ensures CheckThenIgnore(p, xs, result) == IgnoreCheck(result)
{
}
