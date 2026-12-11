// KB 11: OR_TO_UNION
// Shape: `WHERE p OR q` becomes two branches combined with UNION / UNION ALL.
// Proves:
//   * the bag-valued UNION ALL form is equivalent to the disjunctive filter
//     when the branches are mutually exclusive;
//   * the set-valued UNION form is equivalent without that precondition.
// IMPORTANT: UNION ALL does not preserve row order. The proof therefore compares
// multisets, not sequences; ordering is a separate differential obligation.
include "PatternLib.dfy"

function FnOr<T>(rows: seq<T>, p: T -> bool, q: T -> bool): seq<T>
{
  Filter(r => p(r) || q(r), rows)
}

function UnionAll<T>(rows: seq<T>, p: T -> bool, q: T -> bool): seq<T>
{
  Filter(p, rows) + Filter(q, rows)
}

lemma OrToUnionAllBag<T>(rows: seq<T>, p: T -> bool, q: T -> bool)
  requires forall r :: !(p(r) && q(r))
  ensures multiset(FnOr(rows, p, q)) == multiset(UnionAll(rows, p, q))
  decreases |rows|
{
  if |rows| > 0 {
    var x := rows[0];
    var rest := rows[1..];
    FilterCons(r => p(r) || q(r), x, rest);
    FilterCons(p, x, rest);
    FilterCons(q, x, rest);
    OrToUnionAllBag(rest, p, q);
    if p(x) {
      assert !q(x);
      assert FnOr(rows, p, q) == [x] + FnOr(rest, p, q);
      assert UnionAll(rows, p, q) == [x] + Filter(p, rest) + Filter(q, rest);
    } else if q(x) {
      assert !p(x);
      assert FnOr(rows, p, q) == [x] + FnOr(rest, p, q);
      assert UnionAll(rows, p, q) == Filter(p, rest) + ([x] + Filter(q, rest));
    } else {
      assert FnOr(rows, p, q) == FnOr(rest, p, q);
      assert UnionAll(rows, p, q) == UnionAll(rest, p, q);
    }
  }
}

function UnionSet<T>(rows: set<T>, p: T -> bool, q: T -> bool): set<T>
{
  SelectSet(rows, p) + SelectSet(rows, q)
}

lemma OrToUnionSet<T>(rows: set<T>, p: T -> bool, q: T -> bool)
  ensures SelectSet(rows, r => p(r) || q(r)) == UnionSet(rows, p, q)
{
}
