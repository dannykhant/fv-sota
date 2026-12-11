// KB 13: CTE_OPTIMIZATION
// Shape: a CTE is inlined (or an unused CTE is removed) so the optimizer can
// combine its predicates with the outer query. Proves the inlined predicate is
// equivalent to filtering the CTE result, and that an unused CTE is removable.
// Materialization is a cost decision, not a semantic one; the semantic identity
// here covers the inline/remove steps.
include "PatternLib.dfy"

datatype Row = Row(id: int, flag: bool)

function Cte(rows: set<Row>, p: Row -> bool): set<Row>
{
  SelectSet(rows, p)
}

// Reference: filter inside the CTE, then filter the CTE result.
function FnX(rows: set<Row>, p: Row -> bool, q: Row -> bool): set<Row>
{
  SelectSet(Cte(rows, p), q)
}

// Candidate: inline the CTE and merge the predicates.
function FnY(rows: set<Row>, p: Row -> bool, q: Row -> bool): set<Row>
{
  SelectSet(rows, r => p(r) && q(r))
}

lemma InlineEq(rows: set<Row>, p: Row -> bool, q: Row -> bool)
  ensures FnX(rows, p, q) == FnY(rows, p, q)
{
}

// Reference: compute a CTE that the rest of the query never reads.
function FnXUnused(rows: set<Row>, p: Row -> bool, q: Row -> bool): set<Row>
{
  var unused := Cte(rows, p);
  SelectSet(rows, q)
}

// Candidate: remove the unused CTE.
function FnYUnused(rows: set<Row>, q: Row -> bool): set<Row>
{
  SelectSet(rows, q)
}

lemma RemoveUnusedEq(rows: set<Row>, p: Row -> bool, q: Row -> bool)
  ensures FnXUnused(rows, p, q) == FnYUnused(rows, q)
{
}
