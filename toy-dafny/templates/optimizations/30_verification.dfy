// KB 30: VERIFICATION
// Shape: compare original and optimized results, then map evidence to
// PROVED / REFUTED / UNKNOWN / UNSUPPORTED. Proves the status gate is sound:
// PROVED implies observed equality, REFUTED carries a concrete difference, and
// a failed proof alone is never reported as REFUTED.
include "PatternLib.dfy"

datatype Row = Row(id: int, value: int)

datatype Status = PROVED | REFUTED | UNKNOWN | UNSUPPORTED

function Classify(
  original: set<Row>,
  optimized: set<Row>,
  verifierProved: bool,
  modelTrusted: bool
): Status
{
  if original != optimized then
    REFUTED
  else if !modelTrusted then
    UNSUPPORTED
  else if verifierProved then
    PROVED
  else
    UNKNOWN
}

lemma ProvedImpliesEqual(original: set<Row>, optimized: set<Row>, verifierProved: bool, modelTrusted: bool)
  requires Classify(original, optimized, verifierProved, modelTrusted) == PROVED
  ensures original == optimized
{
}

lemma RefutedHasDifference(original: set<Row>, optimized: set<Row>, verifierProved: bool, modelTrusted: bool)
  requires Classify(original, optimized, verifierProved, modelTrusted) == REFUTED
  ensures original != optimized
{
}

lemma UnknownIsNotRefuted(original: set<Row>, optimized: set<Row>, verifierProved: bool, modelTrusted: bool)
  requires Classify(original, optimized, verifierProved, modelTrusted) == UNKNOWN
  ensures original == optimized
  ensures !verifierProved
{
}

lemma UnsupportedIsNotProved(original: set<Row>, optimized: set<Row>, verifierProved: bool, modelTrusted: bool)
  requires Classify(original, optimized, verifierProved, modelTrusted) == UNSUPPORTED
  ensures !modelTrusted
{
}
