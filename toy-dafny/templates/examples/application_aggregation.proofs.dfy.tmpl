// Checked proof sidecar; generated from the per-example proof template.
lemma SumByEqSumInts<T>(f: T -> int, xs: seq<T>)
  ensures SumBy(f, xs) == SumInts(MapSeq(f, xs))
  decreases |xs|
{
  if |xs| > 0 {
    SumByEqSumInts(f, xs[1..]);
  }
}

lemma FnXEqFnY(rows: seq<Row>)
  ensures FnX(rows) == FnYCandidate(rows)
{
  SumByEqSumInts((r: Row) => r.amount, Filter(Paid, rows));
}
