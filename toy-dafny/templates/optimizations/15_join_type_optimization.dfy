// KB 15: JOIN_TYPE_OPTIMIZATION
// Shape: a JOIN used only for existence becomes a semi-join; an outer join
// becomes an inner join when null-preserving behavior is provably irrelevant.
// Proves both rewrites under their explicit preconditions.
include "PatternLib.dfy"

datatype A = A(id: int)
datatype B = B(id: int)
datatype MaybeB = Absent | Present(B)

function Join(left: set<A>, right: set<B>, on: (A, B) -> bool): set<(A, B)>
{
  set l, r | l in left && r in right && on(l, r) :: (l, r)
}

function ExistsSemiJoin(left: set<A>, right: set<B>, on: (A, B) -> bool): set<A>
{
  set l | l in left && (exists r :: r in right && on(l, r)) :: l
}

function JoinDistinctLeft(left: set<A>, right: set<B>, on: (A, B) -> bool): set<A>
{
  set l, r | l in left && r in right && on(l, r) :: l
}

lemma JoinToSemiJoin(left: set<A>, right: set<B>, on: (A, B) -> bool)
  ensures ExistsSemiJoin(left, right, on) == JoinDistinctLeft(left, right, on)
{
}

function LeftOuter(left: set<A>, right: set<B>, on: (A, B) -> bool): set<(A, MaybeB)>
{
  (set l, r | l in left && r in right && on(l, r) :: (l, Present(r))) +
  (set l | l in left && !(exists r :: r in right && on(l, r)) :: (l, Absent))
}

function InnerAsMaybe(left: set<A>, right: set<B>, on: (A, B) -> bool): set<(A, MaybeB)>
{
  set l, r | l in left && r in right && on(l, r) :: (l, Present(r))
}

lemma OuterToInnerWhenTotal(left: set<A>, right: set<B>, on: (A, B) -> bool)
  requires forall l :: l in left ==> (exists r :: r in right && on(l, r))
  ensures LeftOuter(left, right, on) == InnerAsMaybe(left, right, on)
{
}
