"""Run with python -I python_client/test_installed.py after installing the wheel."""
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from io import StringIO
from unittest.mock import patch
import json
import os
import unittest

from pullprice import __main__ as cli
from pullprice import _quickstart as directory


class Installed(unittest.TestCase):
    def run_cli(self, *args):
        output = StringIO()
        with redirect_stdout(output):
            code = cli.main(list(args))
        return code, json.loads(output.getvalue())

    def test_no_partial_or_keyed_fallback(self):
        with patch.dict(os.environ, PULLPRICE_KEY="do-not-use"), patch("http.client.HTTPSConnection.connect") as conn:
            code, result = self.run_cli("sample", "517045", "724662")
            conn.assert_not_called()
        self.assertEqual(code, 1)
        self.assertEqual(result["outsideProductIds"], [724662])
        self.assertEqual(result["products"], [])
        self.assertEqual(result["api"]["prices"], "pullprice quotes 517045 724662")
        self.assertTrue(result["api"]["signup"].endswith("product=517045&compare=724662#selected-api"))
        self.assertNotIn("do-not-use", json.dumps(result))

    def test_catalog_and_commands(self):
        self.assertEqual(len({r[0] for r in directory.directory()}), 7)
        def fake(rows, read, today):
            return {"products": [{"tcgplayerProductId": r[1]} for r in rows],
                    "comparisonPreview": "https://api.pull-price.com/try?via=github&product=517045&compare=630870"}
        with patch.object(directory, "quotes", fake):
            code, result = self.run_cli("sample")
        self.assertEqual(code, 0)
        self.assertEqual([p["tcgplayerProductId"] for p in result["products"]], [517045, 630870])
        self.assertEqual(result["api"]["history"], "pullprice history --days 30 --observed-only 517045 630870")

    def test_bad_inputs_do_not_connect(self):
        with patch("http.client.HTTPSConnection.connect") as conn, redirect_stderr(StringIO()):
            for args in [["quotes","1_0"], ["sample","0"], ["sample","1","1"],
                         ["history","--days","91","1"], ["sample", *map(str,range(1,12))]]:
                with self.assertRaises(SystemExit) as err:
                    cli.main(args)
                self.assertNotEqual(err.exception.code, 0)
            conn.assert_not_called()

    def test_sample_history_no_key_or_fallback(self):
        from pullprice import PullPriceError, get_sample_history
        def row(pid, printing):
            return dict(tcgplayerProductId=pid, printing=printing, market=dict(currency="USD", price=None),
                        history=[dict(date="2027-01-02", avg=None, observed=False),
                                 dict(date="2027-01-01", avg=2.5, observed=True)])
        batch = dict(currency="USD", lane="raw", days=30, missing=[],
                     data=[row(630870, "Normal"), row(517045, "Holofoil")])
        with patch.dict(os.environ, PULLPRICE_KEY="never-send"), patch("pullprice.HTTPSConnection") as conn:
            from io import BytesIO
            def reply():
                body = BytesIO(json.dumps(batch).encode())
                body.status = 200
                body.getheader = lambda name: None
                return body
            client = conn.return_value
            client.getresponse.side_effect = reply
            code, cards = self.run_cli("sample-history")
            self.assertEqual(code, 0)
            self.assertEqual(cards[0]["tcgplayerProductId"], 517045)
            self.assertEqual(cards[0]["points"][0]["usd"], "2.5")
            self.assertIsNone(cards[1]["points"][1]["usd"])
            self.assertEqual(client.request.call_args.args, ("GET", "/examples/history.json"))
            self.assertNotIn("Authorization", client.request.call_args.kwargs["headers"])
            self.assertNotIn("never-send", str(client.mock_calls))
            self.assertEqual(client.request.call_count, 1)
            batch["data"][0]["printing"] = "Foil"
            with self.assertRaises(PullPriceError):
                get_sample_history()
            batch["data"].pop(0)
            batch["missing"] = [630870]
            with self.assertRaises(PullPriceError):
                get_sample_history()
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                cli.main(["sample-history", "123"])
            self.assertEqual(client.request.call_count, 3)

    def test_price_precision_and_cli_flags(self):
        with patch.object(cli, "get_quotes", return_value=[{"price": Decimal("0.20")}]) as call:
            self.assertEqual(self.run_cli("quotes", "123"), (0, [{"price": "0.20"}]))
            call.assert_called_once_with([123])
        with patch.object(cli, "get_history", return_value=[]) as call:
            self.run_cli("history","--observed-only","--days","7","123")
            call.assert_called_once_with([123], days=7, observed_only=True)
        with patch.object(cli, "find_printings", return_value=[]) as call:
            self.run_cli("find","magic","fdn","001")
            call.assert_called_once_with("magic","fdn","001")


if __name__ == "__main__":
    unittest.main()
