"""Offline checks for watchlist.py. Run python3 -m unittest test_watchlist."""
import contextlib
import csv
from datetime import date
from decimal import Decimal
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import watchlist as w

NOW = date(2026, 6, 8)
ME = dict(plan=dict(historyDays=30, historyBatchSize=2), usage=dict(remaining=50))


def card(pid=1, **kwargs):
    row = dict(tcgplayerProductId=pid, name="Example, card", printing="Cold Foil", basis="market",
               status="quoted", price=Decimal("0.31"), sourcePrice=Decimal("0.31"), asOf="2026-06-01",
               game="example", setCode="ABC", collectorNumber="002")
    return {**row, **kwargs}


def batch(*rows, missing=None):
    return dict(marketOnly=True, maxAgeDays=7, currency="USD", source="tcgcsv_tcgplayer", total=len(rows),
                quoted=sum(r["status"] == "quoted" for r in rows), data=list(rows), missing=missing or [])


def history():
    item = dict(tcgplayerProductId=1, name="Example", printing="Normal",
                market=dict(price=Decimal("1.21"), printing="Normal", basis="market", asOf="2026-06-08", currency="USD"),
                history=[dict(date="2026-06-08", avg=Decimal("1.21"), observed=True), dict(date="2026-06-07", avg=2, observed=True)])
    return dict(days=30, data=[item], missing=[], currency="USD", source="tcgcsv_tcgplayer", lane="raw")


class ImportTest(unittest.TestCase):
    def setUp(self):
        x = patch.object(w, "today", return_value=NOW)
        self.clock = x.start()
        self.addCleanup(x.stop)
        x = patch.object(w, "HTTPSConnection", side_effect=AssertionError("unexpected network access"))
        x.start()
        self.addCleanup(x.stop)

    def run_report(self, text, replies, inventory=True):
        counts = w.load_csv(StringIO(text))
        with patch.object(w, "get", side_effect=replies) as get:
            content, summary = w.report(counts, inventory, 90)
            self.paths = [c.args[0] for c in get.call_args_list]
        return list(csv.DictReader(StringIO(content))), summary

    def test_headers_finish_and_subtotal(self):
        text = ("TCGplayer Product ID,Quantity,Finish\n1,8,Normal\n1,2,Cold Foil\n"
                "01,3, cold   foil \n2,3,Cold Foil\n")
        rows, summary = self.run_report(text, [batch(card(), missing=[2])])
        self.assertEqual(self.paths, ["quotes?tcgplayer_ids=1,2&market_only=true&max_age_days=7"])
        self.assertEqual([r["status"] for r in rows], ["printing_mismatch", "quoted", "unknown_product"])
        self.assertEqual([r["quantity"] for r in rows], ["8", "5", "3"])
        self.assertEqual([r["line_usd"] for r in rows], ["", "1.55", ""])
        self.assertIn("USD 1.55 · 5/16 copies", summary)

    def test_offline_preflight_and_safeguard(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True):
            src = Path(folder, "source.csv")
            src.write_text("TCGplayer ID,Qty\n5,2\n7,1\n", encoding="utf-8-sig")
            original = src.read_bytes()
            output = StringIO()
            with patch("sys.argv", ["watchlist.py", str(src), "--check"]), contextlib.redirect_stdout(output):
                w.main()
            self.assertIn("2 products · 3 copies", output.getvalue())
            with patch("sys.argv", ["watchlist.py", str(src), "-o", str(src)]):
                with self.assertRaisesRegex(SystemExit, "already exists"):
                    w.main()
            self.assertEqual(src.read_bytes(), original)

    def test_bad_inputs(self):
        for text in ["", "id\n1", "sku\n1", "tcgplayer_id,quantitty\n1,7", "tcgplayer_id,quantity,qty\n1,1,7",
                     "tcgplayer_id,TCGplayer ID\n1,2", "tcgplayer_id\n1_2", "tcgplayer_id\n0",
                     "tcgplayer_id\n1000000000", "tcgplayer_id\n2,1", "tcgplayer_id,quantity\n2",
                     *["tcgplayer_id,quantity\n1," + v for v in ["", "-2", "0", "2.5", "1e3", "1000001", "=7"]]]:
            with self.subTest(text=text), self.assertRaises(w.ImportFailure):
                w.load_csv(StringIO(text))

    def test_later_batch_fails_without_output(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder, "cards.csv")
            dest = Path(folder, "out.csv")
            src.write_text("tcgplayer_id\n" + "\n".join(map(str, range(1, 102))))
            with patch("sys.argv", ["watchlist.py", str(src), "--inventory", "-o", str(dest)]), \
                    patch.object(w, "get", side_effect=[ME, batch(*map(card, range(1, 101))), batch()]) as get:
                with self.assertRaisesRegex(SystemExit, "incomplete"):
                    w.main()
            self.assertFalse(dest.exists())
            self.assertEqual(get.call_count, 3)

    def test_over_budget_stops_before_batches(self):
        text = "tcgplayer_id\n" + "\n".join(map(str, range(1, 102)))
        with self.assertRaisesRegex(w.ImportFailure, "Budget 2"):
            self.run_report(text, [{"usage": {"remaining": 1}}])

    def test_nonmarket_and_reference_currencies(self):
        blank = dict(price=None, sourcePrice=None, basis=None, printing=None)
        eur = dict(price=Decimal("1.23"), source="cardmarket", basis="trend", currency="EUR", asOf="2026-05-10")
        retail = dict(asOf="2026-05-12", currency="USD", basis="retail",
                      prices=[dict(source="manapool", finish="foil", price=4)])
        ref = dict(price=2, asOf="2025-10-10", basis="market", printing="Normal")
        data = batch(card(1, **blank, status="regional_only", regionalQuote=eur),
                     card(2, **blank, status="no_quote", retailReference=retail),
                     card(3, **blank, status="reference_only", referenceQuote=ref),
                     card(4, status="not_market", basis="low_ask", price=None),
                     card(5, status="too_old", price=None, asOf="2025-02-01"),
                     card(6, status="unspecified", price=None, basis="unspecified"),
                     card(7, status="no_quote", **blank))
        rows, summary = self.run_report("tcgplayer_id\n1\n2\n3\n4\n5\n6\n7", [data])
        self.assertEqual(rows[0]["trend_eur"], "1.23")
        self.assertEqual(rows[1]["retail_usd_by_source_and_finish"], "manapool foil 4")
        self.assertEqual(rows[2]["reference_usd"], "2")
        self.assertTrue(all(r["line_usd"] == r["price_usd"] == "" for r in rows))
        self.assertIn("unavailable · 0/7", summary)

    def test_malformed_batches(self):
        for data in [batch(), batch(card(2)), batch(card(), card()), batch(card(), missing=[1]),
                     batch(card(price=None)), batch(card(price=0, sourcePrice=0)),
                     batch(card(sourcePrice=10)), batch(card(basis="mid_ask")), batch(card(asOf="2026-05-31")),
                     batch(card(asOf="2026-06-09")), batch(card(status="too_old")),
                     {**batch(card()), "currency": "EUR"}, {**batch(card()), "marketOnly": False},
                     {**batch(card()), "quoted": 0}, {**batch(card()), "maxAgeDays": 30}]:
            with self.subTest(data=data), self.assertRaises(w.ImportFailure):
                self.run_report("tcgplayer_id\n1", [data])

    def test_utc_boundary(self):
        self.clock.side_effect = [NOW, date(2026, 6, 9)]
        with self.assertRaisesRegex(w.ImportFailure, "UTC date changed"):
            self.run_report("tcgplayer_id\n1", [batch(card())])

    def test_formula_safety(self):
        rows, _ = self.run_report("tcgplayer_id,printing\n1,@finish", [batch(card(name="\t=SUM(B:B)"))])
        self.assertTrue(rows[0]["name"].startswith("'"))
        self.assertTrue(rows[0]["requested_printing"].startswith("'"))

    def test_only_observed_averages_set_dates_and_change(self):
        for flags, expected in [
            ([False]*4, ("", "", "")),
            ([False, True, False, False], ("2026-06-07", "2026-06-07", "")),
            ([False, True, True, False], ("2026-06-06", "2026-06-07", "-1")),
            ([True, True, True, True], ("2026-06-06", "2026-06-08", "-2")),
        ]:
            batch = history()
            batch["data"][0]["history"] = [
                dict(date=f"2026-06-0{8-i}", avg=i+1 if i < 3 else None, observed=v)
                for i, v in enumerate(flags)]
            rows, _ = self.run_report("tcgplayer_id\n1", [ME, batch], False)
            self.assertEqual(tuple(rows[0][k] for k in ("first_day", "last_day", "change_usd_per_card")), expected)
            self.assertEqual(len(rows[0]), 15)

    def test_reject_unknown_observation_flags(self):
        for value in (None, "false", 1):
            batch = history()
            batch["data"][0]["history"][0]["observed"] = value
            with self.assertRaises(w.ImportFailure):
                self.run_report("tcgplayer_id\n1", [ME, batch], False)

    def test_history_preflight_is_offline_and_counts_distinct_products(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "input.csv"
            src.write_text("tcgplayer_id,quantity,printing\n1,10,Foil\n1,8,Normal\n2,1,Normal\n")
            output = StringIO()
            with patch("sys.argv", ["watchlist.py", str(src), "--check", "--days", "90"]), contextlib.redirect_stdout(output):
                w.main()
            self.assertIn("Free · 30 days (plan cap) · 2 calls per run", output.getvalue())
            self.assertIn("Hobby · 90 days · 2 calls per run", output.getvalue())
            self.assertIn("?products=2&days=90&refreshes=30#result", output.getvalue())
            self.assertNotIn("Foil", output.getvalue())
        for line, n in zip(w.history_estimate(1000, 30), [501,101,41,21,21], strict=True):
            self.assertIn(f"{n} calls per run · {30*n} for 30 runs", line)

    def test_history_compatibility(self):
        rows, _ = self.run_report("tcgplayer_id,Quantity\n1,3", [ME, history()], False)
        self.assertEqual(self.paths, ["me", "history?tcgplayer_ids=1&days=30"])
        self.assertEqual(len(rows[0]), 15)
        self.assertEqual(rows[0]["change_usd_per_card"], "-0.79")
        self.assertEqual(rows[0]["line_usd"], "3.63")
        rows, _ = self.run_report("tcgplayer_id,Quantity,printing\n1,3,Cold Foil", [ME, history()], False)
        self.assertEqual(rows[0]["status"], "printing_mismatch")
        self.assertEqual(rows[0]["line_usd"], "")
        self.assertEqual(rows[0]["change_usd_per_card"], "")
        with self.assertRaises(w.ImportFailure):
            self.run_report("tcgplayer_id\n1\n2", [ME, history()], False)

    def test_redirect_and_quota_do_not_retry(self):
        for status in (301, 302, 307, 308, 429):
            response = Mock(status=status)
            response.getheader.return_value = "0"
            with patch.dict(os.environ, {"PULLPRICE_KEY": "dummy"}), patch.object(w, "HTTPSConnection") as factory:
                factory.return_value.getresponse.return_value = response
                with self.assertRaisesRegex(w.ImportFailure, f"HTTP {status}"):
                    w.get("me")
                self.assertEqual(factory.call_count, 1)


if __name__ == "__main__":
    unittest.main()
