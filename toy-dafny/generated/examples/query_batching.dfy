// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : query_batching
// kb           : 3 QUERY_BATCHING
// observation  : ordered scalar value per requested id; None for a missing id
// source_hash  : be976ca51dae5b524992a19aaf1b6c6424489568042156743869c637097e9928
// schema_hash  : cdcfa14899503b996c907ccdf409f60830fa5b17883cfe778421afaafba994c6
// template     : query_batching v0.1.0
//
// SQL contract:
//   SELECT id, value FROM account WHERE id IN (...) ORDER BY id
//
// This template proves ordered scalar lookup equivalence for:
//   fnX: one point query per requested id
//   fnY: one IN query, first row per id, None for missing ids

include "../../templates/optimizations/PatternLib.dfy"
include "query_batching.proofs.dfy"

datatype Opt = None | Some(int)
datatype Row = Row(id: int, value: int)

// Reference point lookup: the first row for k, or None.
function Lookup(rows: seq<Row>, k: int): Opt
  decreases |rows|
{
  if |rows| == 0 then None
  else if rows[0].id == k then Some(rows[0].value)
  else Lookup(rows[1..], k)
}

// Contract of the batched query: all rows whose id is in ids, in order.
function Fetch(rows: seq<Row>, ids: seq<int>): seq<Row>
  requires |ids| > 0
  decreases |rows|
{
  if |rows| == 0 then []
  else
    var r := rows[0];
    (if r.id in ids then [r] else []) + Fetch(rows[1..], ids)
}

function FnX(rows: seq<Row>, ids: seq<int>): seq<Opt>
{
  if |ids| == 0 then
    []
  else
    MapSeq((key: int) => Lookup(rows, key), ids)
}

// Build the id -> value map. An earlier row wins, matching point-query order.
function BuildMap(rows: seq<Row>): map<int, int>
  decreases |rows|
{
  if |rows| == 0 then map[]
  else
    var r := rows[0];
    var m := BuildMap(rows[1..]);
    m[r.id := r.value]
}

function LookupAll(m: map<int, int>, ids: seq<int>): seq<Opt>
  decreases |ids|
{
  if |ids| == 0 then []
  else
    [if ids[0] in m then Some(m[ids[0]]) else None] + LookupAll(m, ids[1..])
}

function FnYCandidate(rows: seq<Row>, ids: seq<int>): seq<Opt>
{
  if |ids| == 0 then
    []
  else
    LookupAll(BuildMap(Fetch(rows, ids)), ids)
}

