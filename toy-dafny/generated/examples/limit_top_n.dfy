// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : limit_top_n
// kb           : 20 LIMIT_AND_TOP_N_PUSHDOWN
// observation  : ordered ids of the top-N scores, ordered by points desc then id
// source_hash  : 9941617a3fa727248a493fa71ec9f3ea7c87d04b396bd2df41b776fcb6f6fa50
// schema_hash  : b19f1e58edb345bcabdd4d8858db2dda966c4902081cfe0c668f085b1b63e831
// template     : limit_top_n v0.1.0
//
// SQL contract:
//   SELECT id FROM score ORDER BY points DESC, id LIMIT ?
//
// This template proves that projecting ids after an application-side slice is
// equivalent to pushing the projection through the Top-N operator. The order
// is the shared SortRows order; SQL tie-breaking is checked differentially.

include "../../templates/optimizations/PatternLib.dfy"
include "limit_top_n.proofs.dfy"

datatype Row = Row(id: int, points: int)

function Before(a: Row, b: Row): bool
{
  a.points > b.points || (a.points == b.points && a.id <= b.id)
}

function InsertRow(r: Row, rows: seq<Row>): seq<Row>
  decreases |rows|
{
  if |rows| == 0 then [r]
  else if Before(r, rows[0]) then [r] + rows
  else [rows[0]] + InsertRow(r, rows[1..])
}

function SortRows(rows: seq<Row>): seq<Row>
  decreases |rows|
{
  if |rows| == 0 then [] else InsertRow(rows[0], SortRows(rows[1..]))
}

function IdOf(r: Row): int { r.id }

function FnX(rows: seq<Row>, n: nat): seq<int>
{
  MapSeq(IdOf, Take(SortRows(rows), n))
}

function FnYCandidate(rows: seq<Row>, n: nat): seq<int>
{
  Take(MapSeq(IdOf, SortRows(rows)), n)
}

