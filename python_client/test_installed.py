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
