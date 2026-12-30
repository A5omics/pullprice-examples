import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch

import daily_history as app
from test_uuid_history import batch, plan


class Daily(TestCase):
    def setUp(self):
        self.cards = json.loads(Path(__file__).with_name("dodrio.json").read_text())
        self.a, self.b = [c["cardId"] for c in self.cards]
        token = patch.dict("os.environ", {"PULLPRICE_KEY": "offline"})
        token.start()
        self.addCleanup(token.stop)

    def rows(self, payload, days=30):
        with patch.object(app.uuid_history.api, "_request", return_value=payload) as fetch:
            out = app.export(self.cards, days)
            fetch.assert_called_once_with(f"/v1/history?ids={self.a},{self.b}&days={days}", "offline")
        return list(csv.DictReader(io.StringIO(out)))

    def test_order_cap_carry_precision_and_null(self):
        data = batch(self.b, self.a)
        for row in data["data"]:
            row["printing"] = "Holofoil"
            row["history"][1]["avg"] = Decimal("99.00")
        data["data"][0]["history"][0]["avg"] = None
        self.cards.append(self.cards[0])
        rows = self.rows(data, 90)
        self.assertEqual([r["observed_avg_usd"] for r in rows], ["", "1.23", "", ""])
        self.assertEqual([r["observed"] for r in rows], ["0", "1", "0", "1"])
        self.assertEqual([r["card_id"] for r in rows], [self.a, self.a, self.b, self.b])
        self.assertTrue(all(r["window_limited"] == "1" and r["days_returned"] == "30" for r in rows))

    def test_missing_and_mismatch(self):
        rows = self.rows(batch(self.a, missing=[self.b]))
        self.assertEqual([r["status"] for r in rows], ["printing_mismatch", "missing"])
        self.assertTrue(all(not r["observed_avg_usd"] and not r["date_utc"] for r in rows))

    def test_bad_input_before_network(self):
        with patch.object(app.uuid_history.api, "_request") as request:
            for items in ([], ["uuid"], [dict(self.cards[0], printing="=1+2")]):
                with self.assertRaises(ValueError):
                    app.export(items)
            request.assert_not_called()

    def test_splits_batches_and_no_partial_file(self):
        third = "00000000-0000-4000-8000-000000000001"
        self.cards.append(dict(self.cards[0], cardId=third))
        with tempfile.TemporaryDirectory() as tmp:
            src, dest = Path(tmp)/"input.json", Path(tmp)/"report.csv"
            src.write_text(json.dumps(self.cards))
            with patch("sys.argv", ["daily_history.py", str(src), "--save", str(dest)]), \
                    patch("sys.stderr", new_callable=io.StringIO) as err, \
                    patch.object(app.uuid_history.api, "_request", side_effect=[
                        plan(), batch(self.a, self.b), app.uuid_history.api.PullPriceError("private")]) as req:
                with self.assertRaises(SystemExit):
                    app.main()
                self.assertFalse(dest.exists())
                self.assertNotIn("private", err.getvalue())
                self.assertEqual(req.call_count, 3)
                dest.write_text("keep")
                with self.assertRaises(SystemExit):
                    app.main()
                self.assertEqual(dest.read_text(), "keep")
                self.assertEqual(req.call_count, 3)
