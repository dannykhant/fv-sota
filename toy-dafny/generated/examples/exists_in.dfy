// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : exists_in
// kb           : 9 EXISTS_AND_IN_REWRITE
// observation  : ordered customer ids that have at least one order
// source_hash  : 86e2b66525d42e59dc7e8bdaf748aea38b5466018b4e8cf18a3dc9123b9876c9
// schema_hash  : e728c85871cb60da5f967c464e291b3004100f447e2d4bf1c97a4d8b129a161f
// template     : exists_in v0.1.0
//
// SQL contract:
//   SELECT c.id FROM customer c WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) ORDER BY c.id
//
// This template proves that `IN (subquery)` and `EXISTS`/semi-join select the
// same outer rows. Bag multiplicity is abstracted away; both SQLite queries
// return one row per outer row.

include "../../templates/optimizations/PatternLib.dfy"
include "exists_in.proofs.dfy"

datatype Outer = Outer(id: int)
datatype Inner = Inner(id: int)

function IdSet(inner: set<Inner>): set<int>
{
  set i | i in inner :: i.id
}

function FnIn(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o | o in outer && o.id in IdSet(inner) :: o
}

function FnExists(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  set o, i | o in outer && i in inner && i.id == o.id :: o
}

function FnX(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  FnIn(outer, inner)
}

function FnYCandidate(outer: set<Outer>, inner: set<Inner>): set<Outer>
{
  FnExists(outer, inner)
}

