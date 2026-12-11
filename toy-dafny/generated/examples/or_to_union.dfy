// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : or_to_union
// kb           : 11 OR_TO_UNION
// observation  : ordered product ids satisfying price < threshold OR stock = 0
// source_hash  : 0be25d8ac158a85f14377b5fdaadfc9a5aa4da4423eb1b138178aa2f861e3b06
// schema_hash  : 7f5acedad98035793666cf06722a3e4e5f924cbf47e26e49f4638427431633ad
// template     : or_to_union v0.1.0
//
// SQL contract:
//   SELECT id FROM product WHERE price < ? UNION SELECT id FROM product WHERE stock = 0 ORDER BY id
//
// This template proves that `P OR Q` and the set-union of the two branches
// select the same rows. SQLite UNION removes duplicates, matching the OR
// predicate over the same base relation.

include "../../templates/optimizations/PatternLib.dfy"
include "or_to_union.proofs.dfy"

datatype Row = Row(id: int, price: int, stock: int)

function P(r: Row): bool { r.price < 10 }
function Q(r: Row): bool { r.stock == 0 }

function OrFilter(rows: set<Row>): set<Row>
{
  SelectSet(rows, (r: Row) => P(r) || Q(r))
}

function UnionSet(rows: set<Row>): set<Row>
{
  SelectSet(rows, P) + SelectSet(rows, Q)
}

function FnX(rows: set<Row>): set<Row>
{
  OrFilter(rows)
}

function FnYCandidate(rows: set<Row>): set<Row>
{
  UnionSet(rows)
}

