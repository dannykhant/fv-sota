// KB 16: JOIN_ELIMINATION
// Shape: remove a lookup join whose columns are never consumed.
// Proves the join can be dropped when the foreign key is total (and unique for
// bag semantics; the set model only needs totality for projection).
// A missing-match counterexample shows why referential integrity is required.
include "PatternLib.dfy"

datatype Outer = Outer(id: int, fk: int, payload: int)
datatype Lookup = Lookup(key: int, name: int)

function JoinProjectOuter(left: set<Outer>, right: set<Lookup>): set<Outer>
{
  set l, r | l in left && r in right && l.fk == r.key :: l
}

function TotalFK(left: set<Outer>, right: set<Lookup>): bool
{
  forall l :: l in left ==> (exists r :: r in right && r.key == l.fk)
}

function UniqueKey(right: set<Lookup>): bool
{
  forall r1, r2 :: r1 in right && r2 in right && r1.key == r2.key ==> r1 == r2
}

lemma JoinElimination(left: set<Outer>, right: set<Lookup>)
  requires TotalFK(left, right)
  requires UniqueKey(right)
  ensures JoinProjectOuter(left, right) == left
{
}

lemma MissingMatchCounterexample()
  ensures JoinProjectOuter({Outer(1, 7, 0)}, {}) == {}
  ensures JoinProjectOuter({Outer(1, 7, 0)}, {}) != {Outer(1, 7, 0)}
{
}
