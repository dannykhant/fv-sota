// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : predicate_pushdown
// kb           : 5 PREDICATE_PUSHDOWN
// observation  : ordered item ids that satisfy price > threshold and active
// source_hash  : fdba4d7c71b8fdb3ab479afcb304c51f718b328d1ac31f6ffc620c065fafc616
// schema_hash  : 0d625d0cfae62e5bb8f641c07f67325350b0f8d5b3db060aa7b04769690489db
// template     : predicate_pushdown v0.1.0
//
// SQL contract:
//   SELECT id FROM item WHERE price > ? AND active = 1 ORDER BY id
//
// This template proves that applying the application predicate after a
// database predicate is equivalent to one combined predicate:
//   fnX: Filter(Q, Filter(P, rows))
//   fnY: Filter(R, rows), where R = P AND Q

include "../../templates/optimizations/PatternLib.dfy"
include "predicate_pushdown.proofs.dfy"

datatype Row = Row(id: int, price: int, active: bool)

function P(r: Row): bool { r.price > 50 }
function Q(r: Row): bool { r.active }
function R(r: Row): bool { P(r) && Q(r) }

function FnX(rows: seq<Row>): seq<Row>
{
  Filter(Q, Filter(P, rows))
}

function FnYCandidate(rows: seq<Row>): seq<Row>
{
  Filter(R, rows)
}

