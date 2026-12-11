// KB 18: SARGABILITY_OPTIMIZATION
// Shape: remove a function/expression from an indexed column so an index range
// can be used. Proves the additive rewrite and the generic date/extract-to-range
// rewrite under the exact predicate-equivalence precondition.
// Time zone/type/collation and range-boundary behavior remain explicit risks.
include "PatternLib.dfy"

function RangeFilter(xs: seq<int>, lo: int, hi: int): seq<int>
{
  Filter(x => lo <= x && x < hi, xs)
}

function ExtractFilter(xs: seq<int>, extract: int -> int, d: int): seq<int>
{
  Filter(x => extract(x) == d, xs)
}

lemma FilterPredEq<T>(p: T -> bool, q: T -> bool, xs: seq<T>)
  requires forall x :: p(x) == q(x)
  ensures Filter(p, xs) == Filter(q, xs)
  decreases |xs|
{
  if |xs| > 0 {
    FilterPredEq(p, q, xs[1..]);
  }
}

// `WHERE indexed + 10 = c`  ->  `WHERE indexed = c - 10`
lemma AdditiveSargable(xs: seq<int>, c: int)
  ensures Filter(x => x + 10 == c, xs) == Filter(x => x == c - 10, xs)
{
  FilterPredEq(x => x + 10 == c, x => x == c - 10, xs);
}

// `WHERE extract(indexed) = d` -> `WHERE indexed >= lo && indexed < hi`
// The extractor must establish the equivalence; Dafny then transfers the proof.
lemma ExtractToRange(xs: seq<int>, extract: int -> int, d: int, lo: int, hi: int)
  requires forall x :: (extract(x) == d) == (lo <= x && x < hi)
  ensures ExtractFilter(xs, extract, d) == RangeFilter(xs, lo, hi)
{
  FilterPredEq(x => extract(x) == d, x => lo <= x && x < hi, xs);
}
