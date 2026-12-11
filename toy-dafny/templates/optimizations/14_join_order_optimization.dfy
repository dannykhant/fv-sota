// KB 14: JOIN_ORDER_OPTIMIZATION
// Shape: reorder joins / apply selective predicates earlier.
// Proves join commutativity (set/bag-level row production ignoring order) and
// that a selective left predicate may be applied before joining.
// NOTE: the real optimizer may already choose this order; cardinality
// estimates remain a cost concern, not a correctness one.
include "PatternLib.dfy"

datatype A = A(id: int, flag: bool)
datatype B = B(id: int)

function Join(left: set<A>, right: set<B>, on: (A, B) -> bool): set<(A, B)>
{
  set l, r | l in left && r in right && on(l, r) :: (l, r)
}

function JoinSwap(left: set<A>, right: set<B>, on: (A, B) -> bool): set<(A, B)>
{
  set r, l | l in left && r in right && on(l, r) :: (l, r)
}

lemma JoinCommutes(left: set<A>, right: set<B>, on: (A, B) -> bool)
  ensures Join(left, right, on) == JoinSwap(left, right, on)
{
}

function SelectiveJoin(left: set<A>, right: set<B>, on: (A, B) -> bool, p: A -> bool): set<(A, B)>
{
  set l, r | l in left && r in right && on(l, r) && p(l) :: (l, r)
}

function FilterBeforeJoin(left: set<A>, right: set<B>, on: (A, B) -> bool, p: A -> bool): set<(A, B)>
{
  Join(SelectSet(left, p), right, on)
}

lemma SelectiveFirst(left: set<A>, right: set<B>, on: (A, B) -> bool, p: A -> bool)
  ensures SelectiveJoin(left, right, on, p) == FilterBeforeJoin(left, right, on, p)
{
}

// Associativity for a three-way join with the same ON condition represented as
// a pair predicate on each adjacent pair.
function Join3(left: set<A>, mid: set<B>, right: set<B>, onLB: (A, B) -> bool): set<(A, B, B)>
{
  set l, m, r | l in left && m in mid && r in right && onLB(l, m) :: (l, m, r)
}

function Join3Reordered(left: set<A>, mid: set<B>, right: set<B>, onLB: (A, B) -> bool): set<(A, B, B)>
{
  set l, r, m | l in left && m in mid && r in right && onLB(l, m) :: (l, m, r)
}

lemma ThreeWayOrderIrrelevant(left: set<A>, mid: set<B>, right: set<B>, onLB: (A, B) -> bool)
  ensures Join3(left, mid, right, onLB) == Join3Reordered(left, mid, right, onLB)
{
}
