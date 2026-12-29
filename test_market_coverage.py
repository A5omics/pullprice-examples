import csv
import io
from pathlib import Path
import unittest

from market_coverage import SNAPSHOT, estimate, summarize


class MarketCoverage(unittest.TestCase):
    def test_catalog(self):
        with SNAPSHOT.open() as stream:
            games = list(csv.DictReader(stream))
        self.assertEqual(len(games), 54)
        self.assertEqual(sum(int(g["market"]) for g in games), 366309)
        for g in games:
            self.assertEqual(sum(int(g[k]) for k in list(g)[5:]), int(g["distinct_products"]))
            self.assertEqual(estimate([g["game"] + "=1"])["catalog_benchmark_percent"],
                             float(g["market_percent"]))
        all_games = estimate([g["game"] + "=" + g["distinct_products"] for g in games])
        self.assertEqual(all_games["distinct_products"], 456577)
        self.assertEqual(all_games["estimated_market_products"], 366309)
        self.assertEqual(all_games["catalog_benchmark_percent"], 80.23)

    def test_mix(self):
        result = estimate(["magic=600", "pokemon=300", "flesh-blood-tcg=100"])
        self.assertEqual(result["catalog_benchmark_percent"], 94.17)
        self.assertEqual(result["quote_batches_at_100_ids"], 10)
        self.assertEqual(estimate(["magic=101"])["quote_batches_at_100_ids"], 2)
        for args in [[], ["bad=10"], ["magic=0"], ["magic=-1"], ["magic=1.5"],
                     ["magic=999999"], ["magic=1", "magic=1"]]:
            with self.assertRaises(ValueError):
                estimate(args)

    def test_sample(self):
        with (Path(__file__).parent / "snapshots/inventory-2026-12-29.csv").open() as src:
            result = summarize(src)
        self.assertEqual(result["quoted_rows"], 4)
        self.assertEqual(result["copies"], 15)
        self.assertEqual(result["quoted_copies"], 14)
        self.assertEqual(result["copy_coverage_percent"], 93.33)
        self.assertEqual(result["copies_by_game_and_status"]["magic"]["regional_only"], 1)

    def test_export(self):
        header = "game,quantity,printing,requested_printing,basis,price_usd,status\n"
        lines = [f"magic,1,Foil,foil,market,{amount},quoted\n" for amount in ("3", "2.3", "0.12")]
        lines += ["magic,2,Foil,Normal,market,,printing_mismatch\n",
                  ",1,,,,,unknown_product\n", "magic,4,Normal,,,,retail_only\n"]
        result = summarize(io.StringIO(header + "".join(lines)))
        self.assertEqual(result["quoted_copies"], 3)
        self.assertEqual(result["copies"], 10)
        self.assertEqual(result["unpriced_copies_by_status"],
                         {"printing_mismatch": 2, "unknown_product": 1, "retail_only": 4})
        for bad in ["", "magic,1", "magic,1,Foil,Normal,market,3,quoted",
                    "magic,1,,,market,0,quoted", "magic,1,,,market,3,too_old",
                    "magic,1,,,low_ask,3,quoted", "magic,1,,,market,NaN,quoted"]:
            with self.assertRaises(ValueError):
                summarize(io.StringIO(header + bad))
