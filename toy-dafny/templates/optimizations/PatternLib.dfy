function Filter<T>(p: T -> bool, xs: seq<T>): seq<T>
  decreases |xs|
{
  if |xs| == 0 then []
  else
    var x := xs[0];
    (if p(x) then [x] else []) + Filter(p, xs[1..])
}

lemma FilterCons<T>(p: T -> bool, x: T, xs: seq<T>)
  ensures Filter(p, [x] + xs) == (if p(x) then [x] else []) + Filter(p, xs)
{
}

lemma FilterLength<T>(p: T -> bool, xs: seq<T>)
  ensures |Filter(p, xs)| <= |xs|
  decreases |xs|
{
  if |xs| > 0 {
    FilterCons(p, xs[0], xs[1..]);
    FilterLength(p, xs[1..]);
  }
}

function MapSeq<T, U>(f: T -> U, xs: seq<T>): seq<U>
  decreases |xs|
{
  if |xs| == 0 then [] else [f(xs[0])] + MapSeq(f, xs[1..])
}

function FlatMap<T, U>(f: T -> seq<U>, xs: seq<T>): seq<U>
  decreases |xs|
{
  if |xs| == 0 then [] else f(xs[0]) + FlatMap(f, xs[1..])
}

function InSeq<T(==)>(x: T, xs: seq<T>): bool
  decreases |xs|
{
  if |xs| == 0 then false else xs[0] == x || InSeq(x, xs[1..])
}

function Take<T>(xs: seq<T>, n: nat): seq<T>
  decreases |xs| + n
{
  if n == 0 || |xs| == 0 then []
  else [xs[0]] + Take(xs[1..], n - 1)
}

lemma TakeMap<T, U>(f: T -> U, xs: seq<T>, n: nat)
  ensures MapSeq(f, Take(xs, n)) == Take(MapSeq(f, xs), n)
  decreases |xs| + n
{
  if n > 0 && |xs| > 0 {
    TakeMap(f, xs[1..], n - 1);
  }
}

lemma TakePrefix<T>(xs: seq<T>, n: nat)
  requires n <= |xs|
  ensures |Take(xs, n)| == n
  decreases |xs| + n
{
  if n > 0 && |xs| > 0 {
    TakePrefix(xs[1..], n - 1);
  }
}

function SetOfSeq<T>(xs: seq<T>): set<T>
{
  set x | x in xs :: x
}

lemma MapSeqLength<T, U>(f: T -> U, xs: seq<T>)
  ensures |MapSeq(f, xs)| == |xs|
  decreases |xs|
{
  if |xs| > 0 {
    MapSeqLength(f, xs[1..]);
  }
}

function DistinctAux<T(==)>(seen: set<T>, xs: seq<T>): seq<T>
  decreases |xs|
{
  if |xs| == 0 then []
  else
    var x := xs[0];
    if x in seen then DistinctAux(seen, xs[1..])
    else [x] + DistinctAux(seen + {x}, xs[1..])
}

function Distinct<T(==)>(xs: seq<T>): seq<T>
{
  DistinctAux({}, xs)
}

lemma DistinctAuxInSeq<T>(x: T, seen: set<T>, xs: seq<T>)
  ensures InSeq(x, DistinctAux(seen, xs)) == (x !in seen && InSeq(x, xs))
  decreases |xs|
{
  if |xs| > 0 {
    var y := xs[0];
    if y in seen {
      DistinctAuxInSeq(x, seen, xs[1..]);
    } else {
      DistinctAuxInSeq(x, seen + {y}, xs[1..]);
      if x == y {
        assert x in seen + {y};
      } else {
        assert (x !in (seen + {y})) == (x !in seen && x != y);
      }
    }
  }
}

lemma DistinctInSeq<T>(x: T, xs: seq<T>)
  ensures InSeq(x, Distinct(xs)) == InSeq(x, xs)
{
  DistinctAuxInSeq(x, {}, xs);
}

lemma InSeqMembership<T>(x: T, xs: seq<T>)
  ensures InSeq(x, xs) == (x in xs)
  decreases |xs|
{
  if |xs| > 0 {
    InSeqMembership(x, xs[1..]);
  }
}

lemma SetOfSeqMem<T>(x: T, xs: seq<T>)
  ensures (x in SetOfSeq(xs)) == (x in xs)
  decreases |xs|
{
  if |xs| > 0 {
    SetOfSeqMem(x, xs[1..]);
  }
}

lemma SetOfSeqEq<T>(xs: seq<T>, ys: seq<T>)
  requires forall x :: InSeq(x, xs) == InSeq(x, ys)
  ensures SetOfSeq(xs) == SetOfSeq(ys)
{
  forall x
    ensures ((x in SetOfSeq(xs)) == (x in SetOfSeq(ys)))
  {
    SetOfSeqMem(x, xs);
    SetOfSeqMem(x, ys);
    InSeqMembership(x, xs);
    InSeqMembership(x, ys);
  }
}

lemma DistinctSet<T>(xs: seq<T>)
  ensures SetOfSeq(Distinct(xs)) == SetOfSeq(xs)
{
  forall x {
    DistinctInSeq(x, xs);
  }
  SetOfSeqEq(Distinct(xs), xs);
}

lemma FilterMem<T>(x: T, p: T -> bool, xs: seq<T>)
  ensures (x in Filter(p, xs)) == (p(x) && x in xs)
  decreases |xs|
{
  if |xs| > 0 {
    FilterMem(x, p, xs[1..]);
  }
}

function SelectSet<T>(rows: set<T>, p: T -> bool): set<T>
{
  set r | r in rows && p(r) :: r
}

lemma SelectSetMem<T>(x: T, rows: set<T>, p: T -> bool)
  ensures (x in SelectSet(rows, p)) == (x in rows && p(x))
{
  if x in SelectSet(rows, p) {
  } else {
  }
}

lemma SetEq<T>(a: set<T>, b: set<T>)
  requires forall x :: (x in a) == (x in b)
  ensures a == b
{
}

lemma FilterAsSelect<T>(p: T -> bool, xs: seq<T>)
  ensures SetOfSeq(Filter(p, xs)) == SelectSet(SetOfSeq(xs), p)
{
  forall x
    ensures ((x in SetOfSeq(Filter(p, xs))) == (x in SelectSet(SetOfSeq(xs), p)))
  {
    SetOfSeqMem(x, Filter(p, xs));
    SetOfSeqMem(x, xs);
    FilterMem(x, p, xs);
    SelectSetMem(x, SetOfSeq(xs), p);
  }
  SetEq(SetOfSeq(Filter(p, xs)), SelectSet(SetOfSeq(xs), p));
}
