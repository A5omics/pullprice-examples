import json
from decimal import Decimal
import unittest
from unittest.mock import patch

import fab_marvel as fab


class MarvelTests(unittest.TestCase):
    def setUp(self):
        self.index = fab.directory()
        self.pair = fab.resolve(self.index, "mst001")

    def test_all_directions(self):
        numbers = [key for key in self.index if isinstance(key, str)]
        self.assertEqual(len(numbers), 133)
        self.assertEqual(len({self.index[n][0]["set_code"] for n in numbers}), 17)
        for number in numbers:
            a, b = self.index[number]
            ids = [card["tcgplayer_product_id"] for card in (a, b)]
            for pid in ids:
                result = fab.report(fab.resolve(self.index, str(pid)))
                self.assertEqual(result["cards"], (a, b))
                self.assertEqual(result["preview"],
                                 f"https://api.pull-price.com/try?via=github&product={ids[0]}&compare={ids[1]}")

    def test_rejects_unknown_or_multiple(self):
        for term in ("Nuu", "MST001,DTD005", "", "0551458", "MST002x"):
            with self.assertRaises(ValueError):
                fab.resolve(self.index, term)

    def test_sample(self):
        with patch("pullprice.get_history", side_effect=AssertionError):
            result = fab.report(self.pair, "sample")["history"]
            self.assertEqual(result["sharedDates"], 1)
            self.assertEqual(len(result["rows"]), 11)
            self.assertEqual(result["rows"][0]["differenceUSD"], Decimal("91.65"))
            self.assertTrue(all(r["differenceUSD"] is None for r in result["rows"][1:]))
            with self.assertRaises(ValueError):
                fab.report(self.index["DTD005"], "sample")

    def test_identity_and_missing_days(self):
        series = [dict(tcgplayerProductId=c["tcgplayer_product_id"], name=c["name"],
                       cardId=c["card_id"], printing=c["price_printing"], game=fab.GAME, days=30,
                       points=[dict(observed=False, date="2026-12-01", usd=Decimal(10)),
                               dict(observed=True, date="2026-12-02", usd=None)]) for c in self.pair]
        with patch("pullprice.get_history", return_value=series) as read:
            self.assertEqual(fab.report(self.pair, "history")["history"]["rows"], [])
            read.assert_called_once_with([551458, 543928], days=30, observed_only=True)
        for key in ("tcgplayerProductId", "name", "cardId", "printing", "game", "days"):
            with self.assertRaises(ValueError):
                fab.align(self.pair, [series[0], {**series[1], key: None}])
        with self.assertRaises(ValueError):
            fab.align(self.pair, series[::-1])

    def test_collisions(self):
        rows = json.loads((fab.ROOT / f"fab-marvel-{fab.DATE}.json").read_text())
        a, b = rows[0]
        for key in ("card_id", "slug", "tcgplayer_product_id", "price_printing", "name"):
            with patch("pathlib.Path.read_text", return_value=json.dumps([[a, {**b, key: a[key]}]])):
                with self.assertRaises(ValueError):
                    fab.directory()
