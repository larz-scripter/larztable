"""Tabular data you can query *and* render — in one small object.

Most tools make you pick: a query/dataframe library (heavy) or a pretty-printer
(no querying). larztable does both, tiny. Load rows, filter/sort/aggregate them
with a fluent, Django-style API, then print a clean terminal table or export to
CSV/Markdown — no pandas, no tabulate, no dependencies.

    from larztable import Table

    t = Table.from_dicts([
        {"name": "Ada", "age": 36, "role": "admin"},
        {"name": "Bo",  "age": 24, "role": "user"},
        {"name": "Cy",  "age": 41, "role": "user"},
    ])

    print(t.where(role="user").sort("age", reverse=True).select("name", "age"))
    t.where(age__gt=30).count()                 # 2
    t.group_by("role").count()                  # a Table of role, count
"""

import csv
import io


def _is_number(value):
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        try:
            float(value)
            return True
        except ValueError:
            return False
    return False


def _num(value):
    return float(value) if not isinstance(value, (int, float)) else value


_OPS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: _is_number(a) and _num(a) > b,
    "gte": lambda a, b: _is_number(a) and _num(a) >= b,
    "lt": lambda a, b: _is_number(a) and _num(a) < b,
    "lte": lambda a, b: _is_number(a) and _num(a) <= b,
    "in": lambda a, b: a in b,
    "contains": lambda a, b: b in a if a is not None else False,
    "icontains": lambda a, b: str(b).lower() in str(a).lower(),
    "startswith": lambda a, b: str(a).startswith(str(b)),
    "endswith": lambda a, b: str(a).endswith(str(b)),
}


class Table(object):
    def __init__(self, rows=None, columns=None):
        self.rows = [dict(r) for r in (rows or [])]
        if columns is not None:
            self.columns = list(columns)
        else:
            cols = []
            for r in self.rows:
                for k in r:
                    if k not in cols:
                        cols.append(k)
            self.columns = cols

    # -- construction ------------------------------------------------------

    @classmethod
    def from_dicts(cls, rows, columns=None):
        return cls(rows, columns)

    @classmethod
    def from_rows(cls, rows, columns):
        return cls([dict(zip(columns, r)) for r in rows], columns)

    @classmethod
    def from_csv(cls, path):
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            return cls(list(reader), reader.fieldnames)

    @classmethod
    def from_csv_string(cls, text):
        reader = csv.DictReader(io.StringIO(text))
        return cls(list(reader), reader.fieldnames)

    # -- query (all return a new Table) -----------------------------------

    def where(self, *predicates, **filters):
        """Keep rows matching every predicate and every ``field[__op]=value``
        filter (ops: gt/gte/lt/lte/ne/in/contains/icontains/startswith/endswith;
        bare field means equality)."""
        conds = list(predicates)

        def make(field, op, value):
            fn = _OPS[op]
            return lambda r: fn(r.get(field), value)

        for key, value in filters.items():
            if "__" in key:
                field, op = key.rsplit("__", 1)
                if op not in _OPS:
                    field, op = key, "eq"
            else:
                field, op = key, "eq"
            conds.append(make(field, op, value))
        rows = [r for r in self.rows if all(c(r) for c in conds)]
        return Table(rows, self.columns)

    def sort(self, *keys, **kw):
        reverse = kw.get("reverse", False)
        def key_fn(r):
            return tuple(_num(r[k]) if _is_number(r.get(k)) else str(r.get(k))
                         for k in keys)
        return Table(sorted(self.rows, key=key_fn, reverse=reverse), self.columns)

    def select(self, *columns):
        cols = list(columns)
        return Table([{c: r.get(c) for c in cols} for r in self.rows], cols)

    def limit(self, n, offset=0):
        return Table(self.rows[offset:offset + n], self.columns)

    def distinct(self, *columns):
        cols = list(columns) or self.columns
        seen, out = set(), []
        for r in self.rows:
            key = tuple(r.get(c) for c in cols)
            if key not in seen:
                seen.add(key)
                out.append(r)
        return Table(out, self.columns)

    # -- aggregates --------------------------------------------------------

    def count(self):
        return len(self.rows)

    def sum(self, column):
        return sum(_num(r[column]) for r in self.rows if _is_number(r.get(column)))

    def avg(self, column):
        nums = [_num(r[column]) for r in self.rows if _is_number(r.get(column))]
        return sum(nums) / len(nums) if nums else None

    def min(self, column):
        nums = [_num(r[column]) for r in self.rows if _is_number(r.get(column))]
        return min(nums) if nums else None

    def max(self, column):
        nums = [_num(r[column]) for r in self.rows if _is_number(r.get(column))]
        return max(nums) if nums else None

    def group_by(self, *columns):
        return Grouped(self, list(columns))

    # -- output ------------------------------------------------------------

    def to_dicts(self):
        return [dict(r) for r in self.rows]

    def to_rows(self):
        return [[r.get(c) for c in self.columns] for r in self.rows]

    def to_csv(self, path=None):
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=self.columns)
        writer.writeheader()
        for r in self.rows:
            writer.writerow({c: r.get(c, "") for c in self.columns})
        text = buf.getvalue()
        if path:
            with open(path, "w", newline="") as f:
                f.write(text)
        return text

    def to_markdown(self):
        lines = ["| " + " | ".join(self.columns) + " |",
                 "| " + " | ".join("---" for _ in self.columns) + " |"]
        for r in self.rows:
            lines.append("| " + " | ".join(str(r.get(c, "")) for c in self.columns) + " |")
        return "\n".join(lines)

    def render(self):
        """A pretty Unicode box table (numbers right-aligned)."""
        cols = self.columns
        if not cols:
            return "(empty table)"
        right = {c: all(_is_number(r.get(c)) for r in self.rows if r.get(c) not in (None, ""))
                 and any(r.get(c) not in (None, "") for r in self.rows) for c in cols}
        widths = {}
        for c in cols:
            widths[c] = max([len(str(c))] + [len(str(r.get(c, ""))) for r in self.rows])

        def fmt(c, value):
            s = "" if value is None else str(value)
            return s.rjust(widths[c]) if right.get(c) else s.ljust(widths[c])

        top = "┌" + "┬".join("─" * (widths[c] + 2) for c in cols) + "┐"
        header = "│ " + " │ ".join(str(c).ljust(widths[c]) for c in cols) + " │"
        sep = "├" + "┼".join("─" * (widths[c] + 2) for c in cols) + "┤"
        bottom = "└" + "┴".join("─" * (widths[c] + 2) for c in cols) + "┘"
        body = ["│ " + " │ ".join(fmt(c, r.get(c)) for c in cols) + " │" for r in self.rows]
        return "\n".join([top, header, sep] + body + [bottom])

    # -- dunder ------------------------------------------------------------

    def __len__(self):
        return len(self.rows)

    def __iter__(self):
        return iter(self.rows)

    def __getitem__(self, i):
        return self.rows[i]

    def __str__(self):
        return self.render()

    def __repr__(self):
        return "Table(%d rows, columns=%s)" % (len(self.rows), self.columns)


class Grouped(object):
    """The result of :meth:`Table.group_by`, aggregated into a new Table."""

    def __init__(self, table, keys):
        self.table = table
        self.keys = keys

    def _groups(self):
        groups = []
        index = {}
        for row in self.table.rows:
            key = tuple(row.get(k) for k in self.keys)
            if key not in index:
                index[key] = len(groups)
                groups.append((key, []))
            groups[index[key]][1].append(row)
        return groups

    def _build(self, agg_name, fn):
        rows = []
        for key, members in self._groups():
            r = dict(zip(self.keys, key))
            r[agg_name] = fn(members)
            rows.append(r)
        return Table(rows, list(self.keys) + [agg_name])

    def count(self, name="count"):
        return self._build(name, lambda members: len(members))

    def sum(self, column, name=None):
        name = name or column + "_sum"
        return self._build(name, lambda m: sum(
            _num(x[column]) for x in m if _is_number(x.get(column))))

    def avg(self, column, name=None):
        name = name or column + "_avg"
        def f(m):
            nums = [_num(x[column]) for x in m if _is_number(x.get(column))]
            return sum(nums) / len(nums) if nums else None
        return self._build(name, f)

    def min(self, column, name=None):
        name = name or column + "_min"
        return self._build(name, lambda m: min(
            (_num(x[column]) for x in m if _is_number(x.get(column))), default=None))

    def max(self, column, name=None):
        name = name or column + "_max"
        return self._build(name, lambda m: max(
            (_num(x[column]) for x in m if _is_number(x.get(column))), default=None))
