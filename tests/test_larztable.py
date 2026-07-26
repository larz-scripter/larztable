"""larztable test suite — pure stdlib unittest, zero dependencies."""

import unittest

from larztable import Table


def people():
    return Table.from_dicts([
        {"name": "Ada", "age": 36, "role": "admin"},
        {"name": "Bo", "age": 24, "role": "user"},
        {"name": "Cy", "age": 41, "role": "user"},
        {"name": "Di", "age": 30, "role": "admin"},
    ])


class TestConstruction(unittest.TestCase):
    def test_from_dicts_infers_columns(self):
        t = people()
        self.assertEqual(t.columns, ["name", "age", "role"])
        self.assertEqual(len(t), 4)

    def test_from_rows(self):
        t = Table.from_rows([["Ada", 36], ["Bo", 24]], columns=["name", "age"])
        self.assertEqual(t[0]["name"], "Ada")

    def test_from_csv_string(self):
        t = Table.from_csv_string("name,age\nAda,36\nBo,24\n")
        self.assertEqual(t.columns, ["name", "age"])
        self.assertEqual(t[0]["age"], "36")     # CSV values are strings


class TestQuery(unittest.TestCase):
    def test_where_eq(self):
        self.assertEqual(len(people().where(role="user")), 2)

    def test_where_operators(self):
        self.assertEqual(len(people().where(age__gt=30)), 2)     # Ada, Cy
        self.assertEqual(len(people().where(age__gte=30)), 3)
        self.assertEqual(len(people().where(age__lt=30)), 1)
        self.assertEqual(len(people().where(role__ne="user")), 2)

    def test_where_in(self):
        self.assertEqual(len(people().where(name__in=["Ada", "Bo"])), 2)

    def test_where_icontains(self):
        self.assertEqual(len(people().where(name__icontains="a")), 1)  # Ada

    def test_where_predicate(self):
        self.assertEqual(len(people().where(lambda r: r["age"] % 2 == 0)), 3)

    def test_where_combined(self):
        self.assertEqual(len(people().where(role="admin", age__gt=32)), 1)  # Ada

    def test_sort(self):
        names = [r["name"] for r in people().sort("age")]
        self.assertEqual(names, ["Bo", "Di", "Ada", "Cy"])

    def test_sort_reverse(self):
        names = [r["name"] for r in people().sort("age", reverse=True)]
        self.assertEqual(names[0], "Cy")

    def test_select(self):
        t = people().select("name")
        self.assertEqual(t.columns, ["name"])
        self.assertNotIn("age", t[0])

    def test_limit(self):
        self.assertEqual(len(people().limit(2)), 2)

    def test_distinct(self):
        self.assertEqual(len(people().distinct("role")), 2)

    def test_chaining(self):
        result = people().where(role="user").sort("age", reverse=True).select("name")
        self.assertEqual([r["name"] for r in result], ["Cy", "Bo"])

    def test_query_returns_new_table(self):
        t = people()
        t.where(role="user")
        self.assertEqual(len(t), 4)              # original unchanged


class TestAggregates(unittest.TestCase):
    def test_count_sum_avg(self):
        t = people()
        self.assertEqual(t.count(), 4)
        self.assertEqual(t.sum("age"), 131)
        self.assertEqual(t.avg("age"), 131 / 4)

    def test_min_max(self):
        t = people()
        self.assertEqual(t.min("age"), 24)
        self.assertEqual(t.max("age"), 41)

    def test_group_by_count(self):
        g = people().group_by("role").count()
        by_role = {r["role"]: r["count"] for r in g}
        self.assertEqual(by_role, {"admin": 2, "user": 2})

    def test_group_by_sum(self):
        g = people().group_by("role").sum("age")
        by_role = {r["role"]: r["age_sum"] for r in g}
        self.assertEqual(by_role["admin"], 66)   # 36 + 30

    def test_group_by_avg(self):
        g = people().group_by("role").avg("age")
        by_role = {r["role"]: r["age_avg"] for r in g}
        self.assertEqual(by_role["user"], (24 + 41) / 2)


class TestOutput(unittest.TestCase):
    def test_to_dicts(self):
        self.assertEqual(len(people().to_dicts()), 4)

    def test_to_csv_roundtrip(self):
        t = people().select("name", "age")
        csv_text = t.to_csv()
        t2 = Table.from_csv_string(csv_text)
        self.assertEqual(t2[0]["name"], "Ada")
        self.assertIn("name,age", csv_text)

    def test_to_markdown(self):
        md = people().select("name", "age").to_markdown()
        self.assertIn("| name | age |", md)
        self.assertIn("| --- | --- |", md)
        self.assertIn("| Ada | 36 |", md)

    def test_render_pretty(self):
        out = people().render()
        self.assertIn("┌", out)
        self.assertIn("│", out)
        self.assertIn("name", out)
        self.assertIn("Ada", out)

    def test_render_numbers_right_aligned(self):
        # ages right-aligned: "24" padded on the left within its column
        out = Table.from_dicts([{"age": 5}, {"age": 100}]).render()
        # the shorter number should have leading spaces (right alignment)
        self.assertIn("  5", out)

    def test_empty_table(self):
        self.assertEqual(Table().render(), "(empty table)")


if __name__ == "__main__":
    unittest.main()
