// KB 09: EXISTS_AND_IN_REWRITE
// Shape: an `IN (subquery)` membership test becomes an EXISTS/semi-join.
// Proves the membership predicate and the semi-join select the same outer rows.
// Duplicate/NULL caveats: this set model deliberately ignores bag multiplicity
// and assumes non-NULL keys; the NULL-aware version lives in template 10.
include "PatternLib.dfy"

datatype Outer = Outer(id: int, payload: int)
datatype Inner = Inner(id: int)

function IdSet(inner: set<Inner>): set<int>
{
  set i | i in inner :: i.id
}

// Reference: `WHERE outer.id IN (SELECT id FROM inner)`.
function FnIn(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && o.id in IdSet(inner) :: o
}

// Candidate: semi-join / EXISTS.
function FnExists(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o, i | o in outer && i in inner && i.id == o.id :: o
}

lemma InEqExists(outer: set<Outer>, inner: set<Inner>)
  ensures FnIn(outer, inner) == FnExists(outer, inner)
{
}

// `NOT IN`/anti-join form, stated only for non-NULL, duplicate-free keys.
function FnNotIn(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && !(o.id in IdSet(inner)) :: o
}

function FnNotExists(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && !(exists i :: i in inner && i.id == o.id) :: o
}

lemma NotInEqNotExists(outer: set<Outer>, inner: set<Inner>)
  ensures FnNotIn(outer, inner) == FnNotExists(outer, inner)
{
}
