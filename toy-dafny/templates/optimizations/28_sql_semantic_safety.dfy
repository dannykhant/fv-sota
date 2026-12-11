// KB 28: SQL_SEMANTIC_SAFETY
// Cross-cutting template: a rewrite is accepted only when its semantic
// preconditions are established. This file encodes the checklist and proves the
// gate is sound (Accept implies every safety check and the equivalence proof).
// Concrete NULL/bag/outer/order examples live in templates 10, 11, 15, and 23.
include "PatternLib.dfy"

datatype Safety = Safety(
  noNull: bool,
  duplicateSafe: bool,
  outerJoinSafe: bool,
  aggregationDefined: bool,
  orderingSafe: bool,
  transactionStable: bool
)

function AllSafe(s: Safety): bool
{
  s.noNull &&
  s.duplicateSafe &&
  s.outerJoinSafe &&
  s.aggregationDefined &&
  s.orderingSafe &&
  s.transactionStable
}

datatype Status = Accept | Reject

function Gate(s: Safety): Status
{
  if AllSafe(s) then Accept else Reject
}

lemma GateSound(s: Safety)
  requires Gate(s) == Accept
  ensures AllSafe(s)
{
}

lemma RejectUnsafe(s: Safety)
  requires !AllSafe(s)
  ensures Gate(s) == Reject
{
}

datatype Evidence = Evidence(
  equivalenceProved: bool,
  safety: Safety,
  differentialValidated: bool
)

function Accepts(e: Evidence): bool
{
  e.equivalenceProved && AllSafe(e.safety) && e.differentialValidated
}

lemma AcceptedRewriteIsSound(e: Evidence)
  requires Accepts(e)
  ensures e.equivalenceProved
  ensures AllSafe(e.safety)
  ensures e.differentialValidated
{
}
