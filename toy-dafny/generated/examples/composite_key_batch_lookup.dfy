// GENERATED PROOF ARTIFACT - DO NOT EDIT BY HAND.
//
// example      : composite_key_batch_lookup
// kb           : 31 COMPOSITE_KEY_BATCH_LOOKUP
// observation  : ordered value lists per requested composite key; [] for a missing key
// source_hash  : 9ab08faca639d76af4eefa366179a20e643f16833f787dec0906f91c9050636e
// schema_hash  : f381d2fe0f453829cff0360defbf02620dc0634d8d9597588df5fda1ed1c4fa6
// template     : composite_key_batch_lookup v0.1.0
//
// SQL contract:
//   SELECT a, b, value FROM child WHERE (a, b) IN (VALUES (?, ?), ...) ORDER BY a, b, value
//
// This template proves ordered value-list equivalence for composite-key
// batching:
//   fnX: one point query per requested (a, b) pair
//   fnY: one tuple-IN query, grouped by pair, default [] for missing pairs

include "../../templates/optimizations/PatternLib.dfy"
include "composite_key_batch_lookup.proofs.dfy"

datatype Key = Key(a: int, b: int)
datatype Row = Row(key: Key, value: int)

function ValuesOf(rows: seq<Row>, k: Key): seq<int>
  decreases |rows|
{
  if |rows| == 0 then []
  else
    var r := rows[0];
    (if r.key == k then [r.value] else []) + ValuesOf(rows[1..], k)
}

function Fetch(rows: seq<Row>, keys: seq<Key>): seq<Row>
  requires |keys| > 0
  decreases |rows|
{
  if |rows| == 0 then []
  else
    var r := rows[0];
    (if r.key in keys then [r] else []) + Fetch(rows[1..], keys)
}

function FnX(rows: seq<Row>, keys: seq<Key>): seq<seq<int>>
{
  if |keys| == 0 then
    []
  else
    MapSeq((key: Key) => ValuesOf(rows, key), keys)
}

function BuildMap(rows: seq<Row>): map<Key, seq<int>>
  decreases |rows|
{
  if |rows| == 0 then map[]
  else
    var r := rows[0];
    var m := BuildMap(rows[1..]);
    m[r.key := [r.value] + (if r.key in m then m[r.key] else [])]
}

function LookupAll(m: map<Key, seq<int>>, keys: seq<Key>): seq<seq<int>>
  decreases |keys|
{
  if |keys| == 0 then []
  else [if keys[0] in m then m[keys[0]] else []] + LookupAll(m, keys[1..])
}

function FnYCandidate(rows: seq<Row>, keys: seq<Key>): seq<seq<int>>
{
  if |keys| == 0 then
    []
  else
    LookupAll(BuildMap(Fetch(rows, keys)), keys)
}

