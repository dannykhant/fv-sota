// KB 02: N_PLUS_ONE_QUERY_ELIMINATION
// Shape: one point query per parent id becomes one batched `IN (...)` query,
// with rows grouped by parent and missing parents defaulting to [].
// Proves exact ordered child-id equivalence for the pure data transformation.
// Assumptions: rows are observed in the query's ORDER BY order and empty id
// lists are short-circuited before the batched query. Driver parameter limits,
// SQL execution, and transaction behavior remain differential obligations.
include "PatternLib.dfy"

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

// Reference implementation: one list per requested id, in ids order.
function FnX(rows: seq<Row>, ids: seq<int>): seq<seq<int>>
  decreases |ids|
{
  if |ids| == 0 then []
  else [ChildrenOf(rows, ids[0])] + FnX(rows, ids[1..])
}

// Group fetched rows by parent, preserving order within each parent.
function BuildMap(rows: seq<Row>): map<int, seq<int>>
  decreases |rows|
{
  if |rows| == 0 then map[]
  else
    var r := rows[0];
    var m := BuildMap(rows[1..]);
    m[r.parent := [r.child] + (if r.parent in m then m[r.parent] else [])]
}

// Look up each requested id. Missing parents deliberately get [].
function LookupAll(m: map<int, seq<int>>, ids: seq<int>): seq<seq<int>>
  decreases |ids|
{
  if |ids| == 0 then []
  else [if ids[0] in m then m[ids[0]] else []] + LookupAll(m, ids[1..])
}

// Candidate extracted from fnY. This is the body Dafny actually checks.
function FnYCandidate(rows: seq<Row>, ids: seq<int>): seq<seq<int>>
{
  if |ids| == 0 then []
  else LookupAll(BuildMap(Fetch(rows, ids)), ids)
}

lemma ChildrenOfCons(r: Row, rest: seq<Row>, p: int)
  ensures ChildrenOf([r] + rest, p) ==
    (if r.parent == p then [r.child] else []) + ChildrenOf(rest, p)
{
}

lemma FetchCons(r: Row, rest: seq<Row>, ids: seq<int>)
  requires |ids| > 0
  ensures Fetch([r] + rest, ids) ==
    (if r.parent in ids then [r] else []) + Fetch(rest, ids)
{
}

// Filtering the batched rows by p equals filtering all rows by p, provided p
// was requested.
lemma FetchCorrect(rows: seq<Row>, ids: seq<int>, p: int)
  requires p in ids
  ensures ChildrenOf(Fetch(rows, ids), p) == ChildrenOf(rows, p)
  decreases |rows|
{
  if |rows| == 0 {
  } else {
    var r := rows[0];
    var rest := rows[1..];
    var fetchedRest := Fetch(rest, ids);
    assert rows == [r] + rest;
    assert |ids| > 0;
    FetchCorrect(rest, ids, p);
    FetchCons(r, rest, ids);
    ChildrenOfCons(r, rest, p);
    if r.parent == p {
      assert r.parent in ids;
      assert Fetch(rows, ids) == [r] + fetchedRest;
      ChildrenOfCons(r, fetchedRest, p);
    } else {
      if r.parent in ids {
        ChildrenOfCons(r, fetchedRest, p);
      } else {
        assert Fetch(rows, ids) == fetchedRest;
      }
    }
  }
}

// The grouped map's entry for p equals the per-parent filter of all rows.
lemma BuildMapCorrect(rows: seq<Row>, p: int)
  ensures (if p in BuildMap(rows) then BuildMap(rows)[p] else [])
        == ChildrenOf(rows, p)
  decreases |rows|
{
  if |rows| == 0 {
  } else {
    var r := rows[0];
    var rest := rows[1..];
    BuildMapCorrect(rest, p);
    assert BuildMap(rows) ==
      BuildMap(rest)[r.parent :=
        [r.child] + (if r.parent in BuildMap(rest) then BuildMap(rest)[r.parent] else [])];
  }
}

// If every requested id's lookup matches ChildrenOf, LookupAll matches FnX.
lemma LookupAllSpec(m: map<int, seq<int>>, rows: seq<Row>, ids: seq<int>)
  requires forall p :: p in ids ==>
    (if p in m then m[p] else []) == ChildrenOf(rows, p)
  ensures LookupAll(m, ids) == FnX(rows, ids)
  decreases |ids|
{
  if |ids| == 0 {
  } else {
    assert ids[0] in ids;
    LookupAllSpec(m, rows, ids[1..]);
  }
}

lemma FnYCandidateCorrect(rows: seq<Row>, ids: seq<int>)
  ensures FnYCandidate(rows, ids) == FnX(rows, ids)
{
  if |ids| == 0 {
  } else {
    var m := BuildMap(Fetch(rows, ids));

    forall p | p in ids
      ensures (if p in m then m[p] else []) == ChildrenOf(rows, p)
    {
      BuildMapCorrect(Fetch(rows, ids), p);
      FetchCorrect(rows, ids, p);
    }

    LookupAllSpec(m, rows, ids);
  }
}

// Main equivalence theorem.
lemma FnXEqFnY(rows: seq<Row>, ids: seq<int>)
  ensures FnX(rows, ids) == FnYCandidate(rows, ids)
{
  FnYCandidateCorrect(rows, ids);
}
