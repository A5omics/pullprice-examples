"""Exercise the published notebook offline using its checked-in code and source CSV."""
import csv
from datetime import date
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).parent


class DodrioNotebook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        notebook = json.loads((ROOT / "pokemon-price-history.ipynb").read_text(encoding="utf-8"))
        cls.code = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]

    def test_snapshot(self):
        scope = {}
        exec(self.code[0].split("for product, values")[0], scope)
        with (ROOT / "snapshots/dodrio-2026-12-30.csv").open() as source:
            rows = list(csv.DictReader(source))
        for item in json.loads((ROOT / "dodrio.json").read_text()):
            selected = [row for row in rows if row["card_id"] == item["cardId"]]
            self.assertEqual([row["date_utc"] for row in selected],
                             [date(2026, 12, day).isoformat() for day in range(1, 31)])
            self.assertEqual(scope["observations"][item["productId"]],
                             [float(r["observed_avg_usd"]) if r["observed"] == "1" else None for r in selected])

    def test_quotes(self):
        scope = {}
        exec(self.code[-1].split("for product, (edition, name)")[0], scope)
        header = "tcgplayer_id,name,collector_number,printing,basis,price_usd,as_of\n"
        row = "516654,Dodrio,085/165,Holofoil,market,0.28,2026-12-23\n"

        def quote(data):
            return scope["market"](header + data, 516654, date(2026, 12, 30))

        self.assertIn("$0.28 USD", quote(row))
        for field, value in [("market", "low_ask"), ("0.28", ""), ("0.28", "0.00"),
                             ("12-23", "12-22"), ("12-23", "12-31")]:
            self.assertEqual(quote(row.replace(field, value)), "No current market quote")
        for data in ["", row * 2, row.replace("Holofoil", "Normal"), row.replace("Dodrio", "Other"),
                     row.replace("085", "086"), row.replace("516654", "565454")]:
            with self.assertRaises(ValueError):
                quote(data)
