// KB 31: COMPOSITE_KEY_BATCH_LOOKUP
// Shape: per-row SELECTs using a 2-column key become one tuple-IN batch query,
// then the rows are re-indexed by the composite key.
// This is the N+1 proof generalized from int keys to 2-tuples. It preserves
// ordered per-key child lists, missing-key defaults, and duplicate requested
// keys. Read-modify-write duplicate-key delta aggregation is a separate write
// obligation; the lookup equivalence proved here is the read half.
include "PatternLib.dfy"

datatype Key = Key(a: int, b: int)
datatype Row = Row(key: Key, child: int)

function ChildrenOf(rows: seq<Row>, k: Key): seq<int>
  decreases |rows|
{
  if |rows| == 0 then []
  else
    var r := rows[0];
    (if r.key == k then [r.child] else []) + ChildrenOf(rows[1..], k)
}

// Contract of `WHERE (a,b) IN ((?,?),(?,?),...)`; the empty list is rejected.
function Fetch(rows: seq<Row>, keys: seq<Key>): seq<Row>
  requires |keys| > 0
  decreases |rows|
{
  if |rows| == 0 then []
  else
    var r := rows[0];
    (if r.key in keys then [r] else []) + Fetch(rows[1..], keys)
}

// Reference: one tuple-key point query per requested key.
function FnX(rows: seq<Row>, keys: seq<Key>): seq<seq<int>>
  decreases |keys|
{
  if |keys| == 0 then []
  else [ChildrenOf(rows, keys[0])] + FnX(rows, keys[1..])
}

function BuildMap(rows: seq<Row>): map<Key, seq<int>>
  decreases |rows|
{
  if |rows| == 0 then map[]
  else
    var r := rows[0];
    var m := BuildMap(rows[1..]);
    m[r.key := [r.child] + (if r.key in m then m[r.key] else [])]
}

function LookupAll(m: map<Key, seq<int>>, keys: seq<Key>): seq<seq<int>>
  decreases |keys|
{
  if |keys| == 0 then []
  else [if keys[0] in m then m[keys[0]] else []] + LookupAll(m, keys[1..])
}

// Candidate extracted from the batched implementation.
function FnYCandidate(rows: seq<Row>, keys: seq<Key>): seq<seq<int>>
{
  if |keys| == 0 then []
  else LookupAll(BuildMap(Fetch(rows, keys)), keys)
}

lemma ChildrenOfCons(r: Row, rest: seq<Row>, k: Key)
  ensures ChildrenOf([r] + rest, k) ==
    (if r.key == k then [r.child] else []) + ChildrenOf(rest, k)
{
}

lemma FetchCons(r: Row, rest: seq<Row>, keys: seq<Key>)
  requires |keys| > 0
  ensures Fetch([r] + rest, keys) ==
    (if r.key in keys then [r] else []) + Fetch(rest, keys)
{
}

lemma FetchCorrect(rows: seq<Row>, keys: seq<Key>, k: Key)
  requires k in keys
  ensures ChildrenOf(Fetch(rows, keys), k) == ChildrenOf(rows, k)
  decreases |rows|
{
  if |rows| == 0 {
  } else {
    var r := rows[0];
    var rest := rows[1..];
    var fetchedRest := Fetch(rest, keys);
    assert rows == [r] + rest;
    assert |keys| > 0;
    FetchCorrect(rest, keys, k);
    FetchCons(r, rest, keys);
    ChildrenOfCons(r, rest, k);
    if r.key == k {
      assert r.key in keys;
      assert Fetch(rows, keys) == [r] + fetchedRest;
      ChildrenOfCons(r, fetchedRest, k);
    } else {
      if r.key in keys {
        ChildrenOfCons(r, fetchedRest, k);
      } else {
        assert Fetch(rows, keys) == fetchedRest;
      }
    }
  }
}

lemma BuildMapCorrect(rows: seq<Row>, k: Key)
  ensures (if k in BuildMap(rows) then BuildMap(rows)[k] else [])
        == ChildrenOf(rows, k)
  decreases |rows|
{
  if |rows| == 0 {
  } else {
    var r := rows[0];
    var rest := rows[1..];
    BuildMapCorrect(rest, k);
    assert BuildMap(rows) ==
      BuildMap(rest)[r.key :=
        [r.child] + (if r.key in BuildMap(rest) then BuildMap(rest)[r.key] else [])];
  }
}

lemma LookupAllSpec(m: map<Key, seq<int>>, rows: seq<Row>, keys: seq<Key>)
  requires forall k :: k in keys ==>
    (if k in m then m[k] else []) == ChildrenOf(rows, k)
  ensures LookupAll(m, keys) == FnX(rows, keys)
  decreases |keys|
{
  if |keys| == 0 {
  } else {
    assert keys[0] in keys;
    LookupAllSpec(m, rows, keys[1..]);
  }
}

lemma FnYCandidateCorrect(rows: seq<Row>, keys: seq<Key>)
  ensures FnYCandidate(rows, keys) == FnX(rows, keys)
{
  if |keys| == 0 {
  } else {
    var m := BuildMap(Fetch(rows, keys));
    forall k | k in keys
      ensures (if k in m then m[k] else []) == ChildrenOf(rows, k)
    {
      BuildMapCorrect(Fetch(rows, keys), k);
      FetchCorrect(rows, keys, k);
    }
    LookupAllSpec(m, rows, keys);
  }
}
