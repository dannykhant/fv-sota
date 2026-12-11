// KB 29: OPTIMIZATION_SELECTION
// Shape: choose an applicable rewrite by safety and estimated benefit, never
// applying an unsafe candidate. Proves soundness of the selection result.
// The cost numbers are placeholders; Adco supplies query-frequency/cardinality
// estimates, while this template checks the decision logic.
include "PatternLib.dfy"

datatype Candidate = Candidate(id: int, safe: bool, benefit: int, cost: int)
datatype MaybeC = NoCandidate | Chosen(Candidate)

function Score(c: Candidate): int { c.benefit - c.cost }

function Better(c: Candidate, current: MaybeC): bool
{
  match current
  case NoCandidate => c.safe
  case Chosen(b) => c.safe && Score(c) > Score(b)
}

function Select(xs: seq<Candidate>): MaybeC
  decreases |xs|
{
  if |xs| == 0 then NoCandidate
  else
    var best := Select(xs[1..]);
    if Better(xs[0], best) then Chosen(xs[0]) else best
}

lemma SelectedIsSafe(xs: seq<Candidate>, c: Candidate)
  requires Select(xs) == Chosen(c)
  ensures c.safe
  ensures InSeq(c, xs)
  decreases |xs|
{
  if |xs| > 0 {
    var best := Select(xs[1..]);
    if Better(xs[0], best) {
      assert c == xs[0];
      InSeqMembership(c, xs);
    } else {
      SelectedIsSafe(xs[1..], c);
      InSeqMembership(c, xs[1..]);
      InSeqMembership(c, xs);
    }
  }
}

lemma NoSelectionMeansNoSafe(xs: seq<Candidate>)
  requires Select(xs) == NoCandidate
  ensures forall c :: InSeq(c, xs) ==> !c.safe
  decreases |xs|
{
  if |xs| > 0 {
    var best := Select(xs[1..]);
    if Better(xs[0], best) {
    } else {
      NoSelectionMeansNoSafe(xs[1..]);
    }
  }
}

lemma SelectedIsBest(xs: seq<Candidate>, c: Candidate)
  requires Select(xs) == Chosen(c)
  ensures forall d :: InSeq(d, xs) && d.safe ==> Score(d) <= Score(c)
  decreases |xs|
{
  if |xs| > 0 {
    var best := Select(xs[1..]);
    if Better(xs[0], best) {
      assert c == xs[0];
      match best {
        case NoCandidate =>
          NoSelectionMeansNoSafe(xs[1..]);
        case Chosen(b) =>
          SelectedIsBest(xs[1..], b);
          assert Score(b) < Score(xs[0]);
      }
    } else {
      SelectedIsBest(xs[1..], c);
      match best {
        case NoCandidate =>
          assert !xs[0].safe;
        case Chosen(b) =>
          assert c == b;
          if xs[0].safe {
            assert Score(xs[0]) <= Score(b);
          }
      }
    }
  }
}
