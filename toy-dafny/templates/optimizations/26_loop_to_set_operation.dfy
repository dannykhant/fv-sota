// KB 26: LOOP_TO_SET_OPERATION
// Shape: an application loop issuing one query per item becomes a set-oriented
// `IN`/`EXISTS`/semi-join. Proves the loop result equals the set operation for
// the existence/select shape and records the call-count reduction.
// Side-effect ordering and per-item error handling remain explicit risks.
include "PatternLib.dfy"

datatype Inner = Inner(id: int, value: int)

// Reference: for each requested id, run an existence/select check.
function LoopResult(ids: seq<int>, inner: set<Inner>): set<int>
  decreases |ids|
{
  if |ids| == 0 then {}
  else
    var id := ids[0];
    var rest := LoopResult(ids[1..], inner);
    if exists i :: i in inner && i.id == id then rest + {id} else rest
}

function InnerIds(inner: set<Inner>): set<int>
{
  set i | i in inner :: i.id
}

lemma InnerIdsMem(id: int, inner: set<Inner>)
  ensures (id in InnerIds(inner)) == (exists i :: i in inner && i.id == id)
{
}

// Candidate: one set-oriented membership operation.
function SetOperation(ids: seq<int>, inner: set<Inner>): set<int>
  decreases |ids|
{
  if |ids| == 0 then {}
  else
    var id := ids[0];
    var rest := SetOperation(ids[1..], inner);
    if id in InnerIds(inner) then rest + {id} else rest
}

lemma LoopEqSet(ids: seq<int>, inner: set<Inner>)
  ensures LoopResult(ids, inner) == SetOperation(ids, inner)
  decreases |ids|
{
  if |ids| > 0 {
    InnerIdsMem(ids[0], inner);
    LoopEqSet(ids[1..], inner);
  }
}

function LoopCalls(ids: seq<int>): nat { |ids| }
function SetCalls(ids: seq<int>): nat { if |ids| == 0 then 0 else 1 }

lemma SetOperationFewerCalls(ids: seq<int>)
  ensures SetCalls(ids) <= LoopCalls(ids)
{
}
