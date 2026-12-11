// KB 06: PROJECTION_PUSHDOWN
// Shape: a projection is moved below a filter so that only required columns
// cross the operator boundary. Proves equivalence when the pushed predicate is
// exactly the original predicate expressed over the projected row.
// The precondition is explicit: every removed column must be unobservable in
// the downstream predicate/consumer.
include "PatternLib.dfy"

datatype Row = Row(id: int, a: int, b: int)
datatype Pair = Pair(id: int, a: int)

function Project(r: Row): Pair { Pair(r.id, r.a) }

function ProjectRows(rows: set<Row>): set<Pair>
{
  set r | r in rows :: Project(r)
}

function SelectRows(rows: set<Row>, p: Row -> bool): set<Row>
{
  set r | r in rows && p(r) :: r
}

function SelectPairs(rows: set<Pair>, p: Pair -> bool): set<Pair>
{
  set r | r in rows && p(r) :: r
}

// Reference: filter the wide row, then project.
function FnX(rows: set<Row>, p: Row -> bool): set<Pair>
{
  ProjectRows(SelectRows(rows, p))
}

// Candidate: project first, filter on the narrow row.
function FnY(rows: set<Row>, q: Pair -> bool): set<Pair>
{
  SelectPairs(ProjectRows(rows), q)
}

lemma FnXEqFnY(rows: set<Row>, p: Row -> bool, q: Pair -> bool)
  requires forall r :: p(r) == q(Project(r))
  ensures FnX(rows, p) == FnY(rows, q)
{
}
