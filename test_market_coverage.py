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
        self.assertEqual(sum(int(g["market"]) for g in games), 366501)
        for g in games:
            self.assertEqual(sum(int(g[k]) for k in list(g)[5:]), int(g["distinct_products"]))
            self.assertEqual(estimate([g["game"] + "=1"])["catalog_benchmark_percent"],
                             float(g["market_percent"]))
        all_games = estimate([g["game"] + "=" + g["distinct_products"] for g in games])
        self.assertEqual(all_games["distinct_products"], 457303)
        self.assertEqual(all_games["estimated_market_products"], 366501)
        self.assertEqual(all_games["catalog_benchmark_percent"], 80.14)

    def test_reference_snapshot(self):
        with SNAPSHOT.open() as stream:
            games = {r["game"]: r for r in csv.DictReader(stream)}
        other = SNAPSHOT.with_name(SNAPSHOT.name.replace("quote-", "reference-"))
        with other.open() as stream:
            refs = list(csv.DictReader(stream))
        self.assertEqual(len(refs), len(games))
        self.assertEqual({r["game"] for r in refs}, set(games))
        fields = ["regional_only", "retail_only", "both", "no_reference"]
        for r in refs:
            match = games[r["game"]]
            self.assertEqual(r["measured_utc"], match["measured_utc"])
            self.assertEqual(r["no_tcgplayer_usd"], match["no_tcgplayer_usd"])
            self.assertTrue(all(int(r[f]) >= 0 for f in fields))
            self.assertEqual(sum(int(r[f]) for f in fields), int(match["no_tcgplayer_usd"]))
        self.assertEqual([sum(int(r[k]) for r in refs) for k in fields], [1927, 155, 5, 14797])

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

    def test_breakdown(self):
        args = ["magic=600", "pokemon=300", "flesh-blood-tcg=100"]
        result = estimate(args, breakdown=True)
        games = result.pop("by_game")
        self.assertEqual(result, estimate(args))
        self.assertEqual(games["magic"]["estimated_products_by_status"]["no_tcgplayer_usd"], 21.78)
        self.assertEqual(games["flesh-blood-tcg"]["estimated_products_by_status"]["low_ask"], round(100 * 1336 / 10907, 2))
        with SNAPSHOT.open() as stream:
            for row in csv.DictReader(stream):
                code = row["game"]
                mix = estimate([code + "=" + row["distinct_products"]], breakdown=True)
                statuses = mix["by_game"][code]["estimated_products_by_status"]
                self.assertEqual(statuses, {k: int(row[k]) for k in list(row)[5:]})

    def test_bad_snapshot(self):
        from market_coverage import _catalog
        header, first, second = SNAPSHOT.read_text().splitlines()[:3]
        for change in [first, second.replace(second.split(",")[0], "other"),
                       second.rsplit(",", 1)[0] + ",-1", second.rsplit(",", 1)[0] + ",999999999"]:
            with self.assertRaises(ValueError):
                _catalog(io.StringIO("\n".join([header, first, change])))

    def test_explanations(self):
        from market_coverage import UNPRICED
        header = "tcgplayer_id,game,quantity,printing,requested_printing,basis,price_usd,status\n"
        statuses = sorted(UNPRICED)
        text = header + "777,magic,1,Foil,Foil,market,1.10,quoted\n" + "".join(
            f"{i+1},magic,2,Foil,Normal,,,{status}\n" for i, status in enumerate(statuses))
        result = summarize(io.StringIO(text), explain=True)
        issues = result.pop("unpriced_rows")
        self.assertEqual(result, summarize(io.StringIO(text)))
        self.assertEqual([r["status"] for r in issues], statuses)
        for i, row in enumerate(issues):
            self.assertEqual((row["csv_line"], row["tcgplayer_id"], row["copies"]), (i+3, i+1, 2))
            self.assertTrue(row["next_step"] and row["reason"])
            self.assertNotIn("price_usd", row)
        for bad in ("0", "-5", "9999999999", "bad"):
            with self.assertRaises(ValueError):
                summarize(io.StringIO(text.replace("777,", bad + ",")), explain=True)

    def test_sample_explanation(self):
        with (Path(__file__).parent / "snapshots/inventory-2026-12-29.csv").open() as src:
            result = summarize(src, explain=True)
        self.assertEqual(len(result["unpriced_rows"]), 1)
        row = result["unpriced_rows"][0]
        self.assertEqual((row["tcgplayer_id"], row["status"]), (109258, "regional_only"))
        self.assertIn("EUR", row["next_step"])

    def test_partial_valuation_and_overlapping_references(self):
        header = "tcgplayer_id,game,quantity,printing,requested_printing,basis,price_usd,status,trend_eur,retail_usd_by_source_and_finish\n"
        priced = "1,magic,3,Foil,Foil,market,1.10,quoted,,\n"
        mixed = "213820,magic,1,,,,,regional_only,1.00,store nonfoil 2.00\n"
        report = summarize(io.StringIO(header + priced + mixed), explain=True)
        self.assertEqual(report["market_subtotal_usd_cents"], 330)
        self.assertIsNone(report["market_total_usd_cents"])
        self.assertIn("retail", report["unpriced_rows"][0]["reason"])
        self.assertIsNone(summarize(io.StringIO(header + mixed))["market_subtotal_usd_cents"])
        self.assertEqual(summarize(io.StringIO(header + priced))["market_total_usd_cents"], 330)

    def test_sample_from_other_directory(self):
        import subprocess, sys, json, tempfile
        with tempfile.TemporaryDirectory() as cwd:
            data = subprocess.check_output([sys.executable, "-B", str(SNAPSHOT.with_name("market_coverage.py").resolve()), "--sample"], cwd=cwd)
        result = json.loads(data)
        self.assertEqual(result["market_subtotal_usd_cents"], 105767)
        self.assertIsNone(result["market_total_usd_cents"])
        self.assertEqual(result["quoted_copies"], 14)
        self.assertEqual(result["sample_export_date"], "2026-12-29")
