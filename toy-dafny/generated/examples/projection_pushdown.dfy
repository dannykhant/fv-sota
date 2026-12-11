// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : projection_pushdown
// kb           : 6 PROJECTION_PUSHDOWN
// observation  : ordered (id, name) pairs for ids above the threshold
// source_hash  : 797b496a45509056dd339bc4a8797642351e9cbd340aa48ffd442bfb92b20943
// schema_hash  : aa0760aef604965da84f3cdb9ba2ef1fdfa21c9cc5cdc7e3851fc0db6ee13dd4
// template     : projection_pushdown v0.1.0
//
// SQL contract:
//   SELECT id, name FROM employee WHERE id > ? ORDER BY id
//
// This template proves that filtering a wide row and then projecting the
// required columns is equivalent to projecting first and filtering the narrow
// row, when the predicate only depends on projected columns.

include "../../templates/optimizations/PatternLib.dfy"
include "projection_pushdown.proofs.dfy"

datatype Wide = Wide(id: int, name: string, salary: int, secret: int)
datatype Pair = Pair(id: int, name: string)

function Project(r: Wide): Pair { Pair(r.id, r.name) }

function Pred(r: Wide): bool { r.id > 100 }
function PairPred(p: Pair): bool { p.id > 100 }

function ProjectRows(rows: set<Wide>): set<Pair>
{
  set r | r in rows :: Project(r)
}

function FnX(rows: set<Wide>): set<Pair>
{
  ProjectRows(SelectSet(rows, Pred))
}

function FnYCandidate(rows: set<Wide>): set<Pair>
{
  SelectSet(ProjectRows(rows), PairPred)
}

