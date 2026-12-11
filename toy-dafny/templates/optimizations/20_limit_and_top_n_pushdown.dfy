// KB 20: LIMIT_AND_TOP_N_PUSHDOWN
// Shape: application slicing / `ORDER BY ... LIMIT n` / projection through a
// Top-N operator. Proves the safe pushdowns and gives a concrete counterexample
// for the unsafe one (pushing LIMIT below a filter without compensation).
include "PatternLib.dfy"

function TopN<T>(xs: seq<T>, n: nat): seq<T> { Take(xs, n) }

lemma ProjectThroughTopN<T, U>(f: T -> U, xs: seq<T>, n: nat)
  ensures MapSeq(f, TopN(xs, n)) == TopN(MapSeq(f, xs), n)
{
  TakeMap(f, xs, n);
}

lemma RepeatedLimit<T>(xs: seq<T>, n: nat, m: nat)
  requires m <= n
  ensures TopN(TopN(xs, n), m) == TopN(xs, m)
  decreases n + m
{
  if m > 0 && |xs| > 0 && n > 0 {
    RepeatedLimit(xs[1..], n - 1, m - 1);
  }
}

// Unsafe pushdown: taking the first n rows before applying the filter loses
// matching rows that occur later in the input.
lemma UnsafeLimitBelowFilter()
  ensures Take(Filter((x: int) => x % 2 == 0, [1, 2, 3, 4]), 2) == [2, 4]
  ensures Filter((x: int) => x % 2 == 0, Take([1, 2, 3, 4], 2)) == [2]
  ensures Take(Filter((x: int) => x % 2 == 0, [1, 2, 3, 4]), 2) !=
          Filter((x: int) => x % 2 == 0, Take([1, 2, 3, 4], 2))
{
}
