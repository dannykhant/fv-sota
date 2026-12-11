// Checked proof sidecar; generated from the per-example proof template.
lemma ValuesOfCons(r: Row, rest: seq<Row>, k: Key)
  ensures ValuesOf([r] + rest, k) ==
    (if r.key == k then [r.value] else []) + ValuesOf(rest, k)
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
  ensures ValuesOf(Fetch(rows, keys), k) == ValuesOf(rows, k)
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
    ValuesOfCons(r, rest, k);
    if r.key == k {
      assert r.key in keys;
      assert Fetch(rows, keys) == [r] + fetchedRest;
      ValuesOfCons(r, fetchedRest, k);
    } else {
      if r.key in keys {
        ValuesOfCons(r, fetchedRest, k);
      } else {
        assert Fetch(rows, keys) == fetchedRest;
      }
    }
  }
}

lemma BuildMapCorrect(rows: seq<Row>, k: Key)
  ensures (if k in BuildMap(rows) then BuildMap(rows)[k] else [])
        == ValuesOf(rows, k)
  decreases |rows|
{
  if |rows| == 0 {
  } else {
    var r := rows[0];
    var rest := rows[1..];
    BuildMapCorrect(rest, k);
    assert BuildMap(rows) ==
      BuildMap(rest)[r.key :=
        [r.value] + (if r.key in BuildMap(rest) then BuildMap(rest)[r.key] else [])];
  }
}

lemma LookupAllSpec(m: map<Key, seq<int>>, rows: seq<Row>, keys: seq<Key>)
  requires forall k :: k in keys ==>
    (if k in m then m[k] else []) == ValuesOf(rows, k)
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
      ensures (if k in m then m[k] else []) == ValuesOf(rows, k)
    {
      BuildMapCorrect(Fetch(rows, keys), k);
      FetchCorrect(rows, keys, k);
    }
    LookupAllSpec(m, rows, keys);
  }
}

lemma FnXEqFnY(rows: seq<Row>, keys: seq<Key>)
  ensures FnX(rows, keys) == FnYCandidate(rows, keys)
{
  FnYCandidateCorrect(rows, keys);
}
