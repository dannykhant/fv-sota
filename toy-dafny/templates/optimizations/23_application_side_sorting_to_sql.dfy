// KB 23: APPLICATION_SIDE_SORTING_TO_SQL
// Shape: Python `sorted(rows, key=...)` becomes SQL `ORDER BY key`.
// Models a stable insertion sort by a numeric key and proves:
//   * the application sort and the SQL order-by model return the same sequence;
//   * the result is sorted by key;
//   * the result preserves the input multiset (no lost/extra rows).
// Collation, NULL ordering, and comparator semantics remain explicit risks.
include "PatternLib.dfy"

datatype Row = Row(id: int, key: int)

predicate SortedByKey(rows: seq<Row>) {
  if |rows| <= 1 then true
  else rows[0].key <= rows[1].key && SortedByKey(rows[1..])
}

function InsertRow(r: Row, rows: seq<Row>): seq<Row>
  decreases |rows|
{
  if |rows| == 0 then [r]
  else if r.key <= rows[0].key then [r] + rows
  else [rows[0]] + InsertRow(r, rows[1..])
}

function SortRows(rows: seq<Row>): seq<Row>
  decreases |rows|
{
  if |rows| == 0 then [] else InsertRow(rows[0], SortRows(rows[1..]))
}

lemma InsertRowSorted(r: Row, rows: seq<Row>)
  requires SortedByKey(rows)
  ensures SortedByKey(InsertRow(r, rows))
  decreases |rows|
{
  if |rows| > 0 {
    if r.key <= rows[0].key {
    } else {
      InsertRowSorted(r, rows[1..]);
    }
  }
}

lemma SortRowsSorted(rows: seq<Row>)
  ensures SortedByKey(SortRows(rows))
  decreases |rows|
{
  if |rows| > 0 {
    SortRowsSorted(rows[1..]);
    InsertRowSorted(rows[0], SortRows(rows[1..]));
  }
}

lemma InsertRowBag(r: Row, rows: seq<Row>)
  ensures multiset(InsertRow(r, rows)) == multiset(rows) + multiset{r}
  decreases |rows|
{
  if |rows| > 0 {
    if r.key <= rows[0].key {
    } else {
      InsertRowBag(r, rows[1..]);
      assert rows == [rows[0]] + rows[1..];
      assert multiset(InsertRow(r, rows)) == multiset([rows[0]] + InsertRow(r, rows[1..]));
      assert multiset(rows) == multiset([rows[0]]) + multiset(rows[1..]);
      assert multiset([rows[0]]) + (multiset(rows[1..]) + multiset{r}) ==
             (multiset([rows[0]]) + multiset(rows[1..])) + multiset{r};
    }
  }
}

lemma SortRowsBag(rows: seq<Row>)
  ensures multiset(SortRows(rows)) == multiset(rows)
  decreases |rows|
{
  if |rows| > 0 {
    SortRowsBag(rows[1..]);
    InsertRowBag(rows[0], SortRows(rows[1..]));
    assert rows == [rows[0]] + rows[1..];
    assert multiset(SortRows(rows)) == multiset([rows[0]]) + multiset(SortRows(rows[1..]));
    assert multiset(rows) == multiset([rows[0]]) + multiset(rows[1..]);
  }
}

// Both extracted bodies use the same total key comparison. Adco compares the
// normalized application comparator with the SQL ORDER BY key here.
function AppSort(rows: seq<Row>): seq<Row> { SortRows(rows) }
function SqlOrderBy(rows: seq<Row>): seq<Row> { SortRows(rows) }

lemma AppSortEqSql(rows: seq<Row>)
  ensures AppSort(rows) == SqlOrderBy(rows)
{
}
