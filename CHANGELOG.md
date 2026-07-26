# Changelog

## 0.1.0

First release. Pure Python, zero dependencies.

- Table from dicts / rows+columns / CSV (file or string).
- Fluent query (returns new Table): where(**field[__op]=value + predicates;
  ops eq/ne/gt/gte/lt/lte/in/contains/icontains/startswith/endswith), sort,
  select, limit/offset, distinct.
- Aggregates: count/sum/avg/min/max; group_by(...).count()/sum()/avg()/min()/max().
- Output: pretty Unicode box table (numbers right-aligned), to_csv (roundtrip),
  to_markdown, to_dicts/to_rows.
- 27 tests.
