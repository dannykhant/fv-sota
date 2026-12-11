// Checked proof sidecar; generated from the per-example proof template.
lemma LookupCons(r: Row, rest: seq<Row>, k: int)
  ensures Lookup([r] + rest, k) ==
    (if r.id == k then Some(r.value) else Lookup(rest, k))
{
}

lemma FetchCons(r: Row, rest: seq<Row>, ids: seq<int>)
  requires |ids| > 0
  ensures Fetch([r] + rest, ids) ==
    (if r.id in ids then [r] else []) + Fetch(rest, ids)
{
}

lemma FetchCorrect(rows: seq<Row>, ids: seq<int>, k: int)
  requires k in ids
  ensures Lookup(Fetch(rows, ids), k) == Lookup(rows, k)
  decreases |rows|
{
  if |rows| == 0 {
  } else {
    var r := rows[0];
    var rest := rows[1..];
    var fetchedRest := Fetch(rest, ids);
    assert rows == [r] + rest;
    assert |ids| > 0;
    FetchCorrect(rest, ids, k);
    FetchCons(r, rest, ids);
    LookupCons(r, rest, k);
    if r.id == k {
      assert r.id in ids;
      assert Fetch(rows, ids) == [r] + fetchedRest;
      LookupCons(r, fetchedRest, k);
    } else {
      if r.id in ids {
        LookupCons(r, fetchedRest, k);
      } else {
        assert Fetch(rows, ids) == fetchedRest;
      }
    }
  }
}

lemma BuildMapCorrect(rows: seq<Row>, k: int)
  ensures (if k in BuildMap(rows) then Some(BuildMap(rows)[k]) else None)
        == Lookup(rows, k)
  decreases |rows|
{
  if |rows| == 0 {
  } else {
    var r := rows[0];
    var rest := rows[1..];
    BuildMapCorrect(rest, k);
    assert rows == [r] + rest;
    LookupCons(r, rest, k);
    if r.id == k {
      assert BuildMap(rows) == BuildMap(rest)[r.id := r.value];
      assert k in BuildMap(rows);
      assert BuildMap(rows)[k] == r.value;
    } else {
      assert r.id != k;
      assert BuildMap(rows) == BuildMap(rest)[r.id := r.value];
      assert (k in BuildMap(rows)) == (k in BuildMap(rest));
      if k in BuildMap(rest) {
        assert BuildMap(rows)[k] == BuildMap(rest)[k];
      }
    }
  }
}

lemma LookupAllSpec(m: map<int, int>, rows: seq<Row>, ids: seq<int>)
  requires forall k :: k in ids ==>
    (if k in m then Some(m[k]) else None) == Lookup(rows, k)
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

    forall k | k in ids
      ensures (if k in m then Some(m[k]) else None) == Lookup(rows, k)
    {
      BuildMapCorrect(Fetch(rows, ids), k);
      FetchCorrect(rows, ids, k);
    }

    LookupAllSpec(m, rows, ids);
  }
}

lemma FnXEqFnY(rows: seq<Row>, ids: seq<int>)
  ensures FnX(rows, ids) == FnYCandidate(rows, ids)
{
  FnYCandidateCorrect(rows, ids);
}
