import unittest
from set_index import load, search


class SetIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load()

    def test_snapshot(self):
        self.assertEqual(len(self.rows), 3636)
        self.assertEqual(len({r["game"] for r in self.rows}), 54)
        self.assertEqual(sum(r["products"] for r in self.rows), 457303)
        self.assertEqual(sum(r["market"] for r in self.rows), 366520)
        self.assertEqual(len(search(self.rows, minimum=90)), 2044)

    def test_reference_counts(self):
        rows = search(self.rows, game="magic")
        self.assertEqual([sum(r[k] for r in rows) for k in
                          ("eur_only", "retail_only", "both", "neither")],
                         [1341, 155, 5, 2778])
        row, = search(rows, code="PSAL-2989")
        self.assertEqual((row["market"], row["eur_only"]), (1, 240))

    def test_search(self):
        row, = search(self.rows, "151", game="pokemon")
        self.assertEqual(row["set_code"], "mew-23237")
        self.assertEqual(search(self.rows, "FINAL Fántasy", code="fin-24219")[0]["market"], 642)
        self.assertEqual(search(self.rows, "mistveil", minimum=90, size=100)[0]["market"], 247)
        self.assertFalse(search(self.rows, game="pokemon", code="fin-24219"))
        with self.assertRaises(ValueError):
            search(self.rows, "///")

    def test_unrounded_cutoff(self):
        row = dict(self.rows[0], products=30001, market=27000)
        self.assertFalse(search([row], minimum=90))
