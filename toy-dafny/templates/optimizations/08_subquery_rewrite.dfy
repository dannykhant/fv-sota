// KB 08: SUBQUERY_REWRITE
// Shape: a correlated EXISTS subquery is rewritten as a join/semi-join.
// Proves the correlated predicate and the relational join select the same
// outer rows. Set semantics make duplicate-row effects explicit: the rewrite is
// bag-safe only when the join is followed by DISTINCT or the inner key is
// unique (see README caveat for KB 08/15).
include "PatternLib.dfy"

datatype Outer = Outer(id: int, name: int)
datatype Inner = Inner(parent: int, amount: int)

// Reference: correlated EXISTS evaluated once per outer row.
function FnX(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && (exists i :: i in inner && i.parent == o.id) :: o
}

// Candidate: relational join, projected back to the outer row.
function FnY(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o, i | o in outer && i in inner && i.parent == o.id :: o
}

lemma FnXEqFnY(outer: set<Outer>, inner: set<Inner>)
  ensures FnX(outer, inner) == FnY(outer, inner)
{
}

// A non-correlated scalar-subquery shape: the inner aggregate is computed once,
// then applied to every outer row. This is the "pre-aggregated relation" form.
function ScalarSubquery(outer: set<Outer>, total: int): set<(Outer, int)>
{
  set o | o in outer :: (o, total)
}

function JoinPreAggregated(outer: set<Outer>, precomputed: set<int>): set<(Outer, int)>
{
  set o, t | o in outer && t in precomputed :: (o, t)
}

lemma ScalarAsJoin(outer: set<Outer>, total: int)
  ensures ScalarSubquery(outer, total) == JoinPreAggregated(outer, {total})
{
}
