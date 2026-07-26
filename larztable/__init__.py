"""larztable — query and render tabular data in one small object. Zero deps.

Load rows, filter/sort/aggregate them with a fluent Django-style API, then pretty-
print a terminal table or export to CSV/Markdown — no pandas, no tabulate.

    from larztable import Table

    t = Table.from_csv("people.csv")
    print(t.where(role="user", age__gt=30).sort("age", reverse=True)
            .select("name", "age"))

    t.where(role="admin").count()
    t.avg("age")
    t.group_by("role").count()          # -> a Table of role, count

The point is that querying and presenting are the *same* tiny tool: `.where()`,
`.sort()`, `.select()`, `.limit()`, `.group_by()`, aggregates, and then
`print(t)`, `t.to_csv()`, or `t.to_markdown()`.

Part of the Larz stack — https://github.com/larz-scripter/larztable
"""

from .table import Grouped, Table

__version__ = "0.1.0"

__all__ = ["Table", "Grouped", "__version__"]
