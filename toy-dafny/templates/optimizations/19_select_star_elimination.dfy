// KB 19: SELECT_STAR_ELIMINATION
// Shape: `SELECT *` (or an intermediate that carries unused columns) is replaced
// by the explicit column list consumed downstream.
// Proves that removing an unread intermediate column does not change the rows
// observed by the consumer.
include "PatternLib.dfy"

datatype Wide = Wide(id: int, a: int, b: int)
datatype Narrow = Narrow(id: int, a: int)

function ProjectNarrow(r: Wide): Narrow { Narrow(r.id, r.a) }

// Reference: carry the full wide row through an intermediate relation.
function CarryWide(rows: set<Wide>): set<Wide>
{
  set r | r in rows :: Wide(r.id, r.a, r.b)
}

function FnX(rows: set<Wide>): set<Narrow>
{
  set r | r in CarryWide(rows) :: ProjectNarrow(r)
}

// Candidate: project the required columns before the intermediate boundary.
function FnY(rows: set<Wide>): set<Narrow>
{
  set r | r in rows :: ProjectNarrow(r)
}

lemma DroppingUnusedColumn(rows: set<Wide>)
  ensures FnX(rows) == FnY(rows)
{
}
