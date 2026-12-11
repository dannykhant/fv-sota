// Checked proof sidecar; generated from the per-example proof template.
lemma FnXEqFnY(rows: set<Wide>)
  ensures FnX(rows) == FnYCandidate(rows)
{
  assert forall r :: Pred(r) == PairPred(Project(r));
}
