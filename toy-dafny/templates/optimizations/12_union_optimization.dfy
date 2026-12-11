// KB 12: UNION_OPTIMIZATION
// Shape: replace `UNION` with `UNION ALL` when duplicate elimination is not
// observable. The set-valued result is always identical; preserving the bag
// (duplicate) result requires the branches to be duplicate-free and disjoint.
// This template proves the set identity and gives a concrete bag counterexample
// that the preconditions must exclude.
include "PatternLib.dfy"

function UnionDistinct<T(==)>(xs: seq<T>, ys: seq<T>): seq<T>
{
  Distinct(xs + ys)
}

function UnionAll<T>(xs: seq<T>, ys: seq<T>): seq<T>
{
  xs + ys
}

lemma UnionSameDistinctRows<T>(xs: seq<T>, ys: seq<T>)
  ensures SetOfSeq(UnionDistinct(xs, ys)) == SetOfSeq(UnionAll(xs, ys))
{
  DistinctSet(xs + ys);
}

// Concrete demonstration that UNION and UNION ALL differ in multiplicity.
lemma DuplicateCounterexample()
  ensures UnionDistinct([1, 1], []) == [1]
  ensures UnionAll([1, 1], []) == [1, 1]
  ensures UnionDistinct([1, 1], []) != UnionAll([1, 1], [])
{
  assert [1, 1] + [] == [1, 1];
  calc {
    UnionDistinct([1, 1], []);
    Distinct([1, 1] + []);
    Distinct([1, 1]);
    DistinctAux<int>({}, [1, 1]);
    [1] + DistinctAux<int>({1}, [1]);
    [1] + [];
    [1];
  }
}
