include "not_in_anti_join.proofs.dfy"

// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : not_in_anti_join
// kb           : 10 NOT_IN_TO_ANTI_JOIN
// observation  : ordered non-blocked customer ids
// source_hash  : f918e701778850b5bcd6c01e3dfd25a8dc0e4d7213bda64aa75097d14de9ff67
// schema_hash  : 418b49b192dbb23518caaff2b2b64b464cdcb9d7e42a39e80323a8c5ad8afa57
// template     : not_in_anti_join v0.1.0
//
// SQL contract:
//   SELECT c.id FROM customer c WHERE NOT EXISTS (SELECT 1 FROM blocked b WHERE b.customer_id = c.id) ORDER BY c.id
//
// This template models SQL three-valued logic. The rewrite is proved only when
// both sides are guaranteed non-NULL; a NULL counterexample is also verified.

datatype Val = NullVal | IntVal(int)
datatype Outer = Outer(key: Val)
datatype Inner = Inner(key: Val)

function NonNull(v: Val): bool
{
  match v
  case NullVal => false
  case IntVal(_) => true
}

function EqVal(a: Val, b: Val): bool
{
  match a
  case NullVal => false
  case IntVal(x) =>
    match b
    case NullVal => false
    case IntVal(y) => x == y
}

function NoNullKeys(rows: set<Inner>): bool
{
  forall i :: i in rows ==> NonNull(i.key)
}

function NoNullOuter(rows: set<Outer>): bool
{
  forall o :: o in rows ==> NonNull(o.key)
}

function NotInTrue(o: Outer, inner: set<Inner>): bool
{
  NonNull(o.key) &&
  NoNullKeys(inner) &&
  (forall i :: i in inner ==> !EqVal(o.key, i.key))
}

function NotExistsTrue(o: Outer, inner: set<Inner>): bool
{
  !(exists i :: i in inner && EqVal(o.key, i.key))
}

function NotInSet(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && NotInTrue(o, inner) :: o
}

function NotExistsSet(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && NotExistsTrue(o, inner) :: o
}

function FnX(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  NotInSet(outer, inner)
}

function FnYCandidate(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  NotExistsSet(outer, inner)
}

