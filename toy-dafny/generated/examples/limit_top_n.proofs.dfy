// Checked proof sidecar; generated from the per-example proof template.
lemma FnXEqFnY(rows: seq<Row>, n: nat)
  ensures FnX(rows, n) == FnYCandidate(rows, n)
{
  TakeMap(IdOf, SortRows(rows), n);
}
