// KB 17: PRE_AGGREGATION_BEFORE_JOIN
// Shape: aggregate fact rows by group before joining the dimension table.
// Proves that, for a group present in the dimension relation, the pre-aggregated
// group total equals the total computed after the join.
// The model fixes the group key and proves the per-group identity; this is the
// local obligation an Adco extractor would instantiate for each GROUP BY key.
include "PatternLib.dfy"

datatype Fact = Fact(group: int, amount: int)
datatype Dim = Dim(group: int, tag: int)

function SumAmounts(fs: seq<Fact>): int
  decreases |fs|
{
  if |fs| == 0 then 0 else fs[0].amount + SumAmounts(fs[1..])
}

function FactsFor(fs: seq<Fact>, g: int): seq<Fact>
{
  Filter((f: Fact) => f.group == g, fs)
}

function GroupSum(fs: seq<Fact>, g: int): int
{
  SumAmounts(FactsFor(fs, g))
}

function JoinedFacts(fs: seq<Fact>, dims: set<Dim>, g: int): seq<Fact>
{
  Filter((f: Fact) => f.group == g && (exists d :: d in dims && d.group == f.group), fs)
}

function JoinedGroupSum(fs: seq<Fact>, dims: set<Dim>, g: int): int
{
  SumAmounts(JoinedFacts(fs, dims, g))
}

lemma FilterPredEq<T>(p: T -> bool, q: T -> bool, xs: seq<T>)
  requires forall x :: p(x) == q(x)
  ensures Filter(p, xs) == Filter(q, xs)
  decreases |xs|
{
  if |xs| > 0 {
    FilterPredEq(p, q, xs[1..]);
  }
}

lemma PreAggregateBeforeJoin(fs: seq<Fact>, dims: set<Dim>, g: int)
  requires exists d :: d in dims && d.group == g
  ensures JoinedGroupSum(fs, dims, g) == GroupSum(fs, g)
{
  FilterPredEq(
    (f: Fact) => f.group == g && (exists d :: d in dims && d.group == f.group),
    (f: Fact) => f.group == g,
    fs
  );
}
