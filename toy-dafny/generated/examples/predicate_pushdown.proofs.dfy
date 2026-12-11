// Checked proof sidecar; generated from the per-example proof template.
lemma FilterAnd<T>(p: T -> bool, q: T -> bool, r: T -> bool, xs: seq<T>)
  requires forall x :: r(x) == (p(x) && q(x))
  ensures Filter(q, Filter(p, xs)) == Filter(r, xs)
  decreases |xs|
{
  if |xs| > 0 {
    var x := xs[0];
    var rest := xs[1..];
    assert xs == [x] + rest;
    FilterCons(p, x, rest);
    FilterCons(r, x, rest);
    FilterAnd(p, q, r, rest);
    assert r(x) == (p(x) && q(x));
    if p(x) {
      assert Filter(p, xs) == [x] + Filter(p, rest);
      FilterCons(q, x, Filter(p, rest));
      if q(x) {
        assert r(x);
        assert Filter(r, xs) == [x] + Filter(r, rest);
      } else {
        assert !r(x);
        assert Filter(r, xs) == Filter(r, rest);
      }
    } else {
      assert !r(x);
      assert Filter(p, xs) == Filter(p, rest);
      assert Filter(r, xs) == Filter(r, rest);
    }
  }
}

lemma FnXEqFnY(rows: seq<Row>)
  ensures FnX(rows) == FnYCandidate(rows)
{
  FilterAnd(P, Q, R, rows);
}
