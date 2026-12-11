// Checked proof sidecar; generated from the per-example proof template.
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

lemma FnXEqFnY(rows: seq<Row>, ids: seq<int>)
  ensures FnX(rows, ids) == FnYCandidate(rows, ids)
{
  FnYCandidateCorrect(rows, ids);
}
