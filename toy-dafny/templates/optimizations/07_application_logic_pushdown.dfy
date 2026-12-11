// KB 07: APPLICATION_LOGIC_PUSHDOWN
// Shape: Python-side filtering/counting/deduplication moves into SQL.
// Proves three representative identities over a sequence/bag model:
// count-after-filter, filter-to-SQL, and DISTINCT.
// Floating-point/NULL/collation differences remain explicit non-goals.
include "PatternLib.dfy"

function CountWhere<T>(p: T -> bool, xs: seq<T>): nat
  decreases |xs|
{
  if |xs| == 0 then 0
  else (if p(xs[0]) then 1 else 0) + CountWhere(p, xs[1..])
}

lemma CountFiltered<T>(p: T -> bool, xs: seq<T>)
  ensures CountWhere(p, Filter(p, xs)) == CountWhere(p, xs)
  decreases |xs|
{
  if |xs| > 0 {
    if p(xs[0]) {
      assert Filter(p, xs) == [xs[0]] + Filter(p, xs[1..]);
      assert CountWhere(p, Filter(p, xs)) == 1 + CountWhere(p, Filter(p, xs[1..]));
      CountFiltered(p, xs[1..]);
    } else {
      assert Filter(p, xs) == Filter(p, xs[1..]);
      CountFiltered(p, xs[1..]);
    }
  }
}

lemma FilterPushdown<T>(p: T -> bool, xs: seq<T>)
  ensures SetOfSeq(Filter(p, xs)) == SelectSet(SetOfSeq(xs), p)
{
  FilterAsSelect(p, xs);
}

lemma DistinctAsSql<T>(xs: seq<T>)
  ensures SetOfSeq(Distinct(xs)) == SetOfSeq(xs)
{
  DistinctSet(xs);
}
