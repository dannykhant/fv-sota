// KB 10: NOT_IN_TO_ANTI_JOIN
// This template models SQL three-valued logic explicitly.
//
//   NOT IN semantics: TRUE only when the outer key is non-NULL and the inner
//   relation has no NULL and no equal key. Any NULL in either side makes the
//   predicate UNKNOWN and excludes the row.
//
//   NOT EXISTS/anti-join semantics: TRUE whenever no equal non-NULL key exists;
//   NULLs never compare equal, so NULL outer keys and NULL inner keys are
//   included.
//
// The rewrite is proved only under the required non-NULL precondition, and a
// concrete counterexample shows why the safety check is mandatory.
include "PatternLib.dfy"

datatype Val = NullVal | IntVal(int)
datatype Outer = Outer(key: Val, payload: int)
datatype Inner = Inner(key: Val)

function NonNull(v: Val): bool
{
  match v
  case NullVal => false
  case IntVal(_) => true
}

// SQL `=`: NULL never equals anything, including NULL.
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

// SQL `o.key NOT IN (SELECT key FROM inner)`, as a TRUE/UNKNOWN/FALSE predicate
// collapsed to "is TRUE".
function NotInTrue(o: Outer, inner: set<Inner>): bool
{
  NonNull(o.key) &&
  NoNullKeys(inner) &&
  (forall i :: i in inner ==> !EqVal(o.key, i.key))
}

// SQL `NOT EXISTS (SELECT 1 FROM inner WHERE inner.key = o.key)`.
function NotExistsTrue(o: Outer, inner: set<Inner>): bool
{
  !(exists i :: i in inner && EqVal(o.key, i.key))
}

function FnX(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && NotInTrue(o, inner) :: o
}

function FnY(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && NotExistsTrue(o, inner) :: o
}

// Safe rewrite: both sides contain only non-NULL keys.
lemma SafeRewrite(outer: set<Outer>, inner: set<Inner>)
  requires NoNullOuter(outer)
  requires NoNullKeys(inner)
  ensures FnX(outer, inner) == FnY(outer, inner)
{
}

// The unsafe case. `NOT IN (NULL)` is UNKNOWN, so the original returns no row,
// but `NOT EXISTS` returns the outer row. Dafny proves the rewrite would be
// wrong here, which is exactly the safety check Adco must enforce.
lemma NullCounterexample()
  ensures FnX({Outer(IntVal(1), 0)}, {Inner(NullVal)}) == {}
  ensures FnY({Outer(IntVal(1), 0)}, {Inner(NullVal)}) == {Outer(IntVal(1), 0)}
  ensures FnX({Outer(IntVal(1), 0)}, {Inner(NullVal)}) !=
          FnY({Outer(IntVal(1), 0)}, {Inner(NullVal)})
{
}
