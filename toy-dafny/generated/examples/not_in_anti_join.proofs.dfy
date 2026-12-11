// Checked proof sidecar; generated from the per-example proof template.
lemma SafeRewrite(outer: set<Outer>, inner: set<Inner>)
  requires NoNullOuter(outer)
  requires NoNullKeys(inner)
  ensures FnX(outer, inner) == FnYCandidate(outer, inner)
{
}

lemma FnXEqFnY(outer: set<Outer>, inner: set<Inner>)
  requires NoNullOuter(outer)
  requires NoNullKeys(inner)
  ensures FnX(outer, inner) == FnYCandidate(outer, inner)
{
  SafeRewrite(outer, inner);
}

lemma NullCounterexample()
  ensures FnX({Outer(IntVal(1))}, {Inner(NullVal)}) == {}
  ensures FnYCandidate({Outer(IntVal(1))}, {Inner(NullVal)}) == {Outer(IntVal(1))}
  ensures FnX({Outer(IntVal(1))}, {Inner(NullVal)}) !=
          FnYCandidate({Outer(IntVal(1))}, {Inner(NullVal)})
{
}
