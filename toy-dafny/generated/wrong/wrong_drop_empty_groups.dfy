// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : wrong_drop_empty_groups
// kb           : 2 N_PLUS_ONE_QUERY_ELIMINATION
// observation  : ordered child ids per requested parent; [] for a missing parent
// source_hash  : 7c2d7ecb95723030022aa942fae52653576acbd2f65273a724226cf1be05b4d7
// schema_hash  : 8c83b41ac20e3b2e26557d3e14c9ca3a621a71c0bdd05e38d5722b3f76d57352
// template     : n_plus_one v0.1.0
//
// SQL contract:
//   SELECT parent_id, id FROM child WHERE parent_id IN (...) ORDER BY parent_id, id
//
// This template proves ordered child-list equivalence for:
//   fnX: one point query per requested parent
//   fnY: one IN query, group by parent, default to [] for missing parents

include "../../templates/optimizations/PatternLib.dfy"
include "wrong_drop_empty_groups.proofs.dfy"

datatype Row = Row(parent: int, child: int)

// Reference semantics: children of p, preserving row order.
function ChildrenOf(rows: seq<Row>, p: int): seq<int>
  decreases |rows|
{
  if |rows| == 0 then []
  else
    var r := rows[0];
    (if r.parent == p then [r.child] else []) + ChildrenOf(rows[1..], p)
}

// Contract of the batched query: all rows whose parent is in ids, in order.
function Fetch(rows: seq<Row>, ids: seq<int>): seq<Row>
  // SQL `IN ()` is invalid on Postgres/MySQL; the caller must short-circuit.
  requires |ids| > 0
  decreases |rows|
{
  if |rows| == 0 then []
  else
    var r := rows[0];
    (if r.parent in ids then [r] else []) + Fetch(rows[1..], ids)
}

// Reference implementation body transpiled from the Python fn_x adapter.
function FnX(rows: seq<Row>, ids: seq<int>): seq<seq<int>>
{
  if |ids| == 0 then
    []
  else
    MapSeq((parent_id: int) => ChildrenOf(rows, parent_id), ids)
}

function BuildMap(rows: seq<Row>): map<int, seq<int>>
  decreases |rows|
{
  if |rows| == 0 then map[]
  else
    var r := rows[0];
    var m := BuildMap(rows[1..]);
    m[r.parent := [r.child] + (if r.parent in m then m[r.parent] else [])]
}

function LookupAll(m: map<int, seq<int>>, ids: seq<int>): seq<seq<int>>
  decreases |ids|
{
  if |ids| == 0 then []
  else [if ids[0] in m then m[ids[0]] else []] + LookupAll(m, ids[1..])
}

// Candidate extracted from fnY. This is the body Dafny checks.
function FnYCandidate(rows: seq<Row>, ids: seq<int>): seq<seq<int>>
{
  if |ids| == 0 then
    []
  else
    var mapping := BuildMap(Fetch(rows, ids));
    MapSeq((parent_id: int) => (if parent_id in mapping then mapping[parent_id] else []), Filter((parent_id: int) => parent_id in mapping, ids))
}

