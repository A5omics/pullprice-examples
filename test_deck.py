from datetime import date
import unittest
from unittest.mock import Mock

from deck import price
from public_prices import HEADER

DAY = date(2027, 1, 1)
ROOT = "https://pull-price.com/cards/magic/fdn-23556/"
CSV = HEADER + f"""
1,1,272,Plains (0272),Normal,0.21,market,2027-01-01,{ROOT}one
2,1,282,Plains (0282),Normal,0.35,market,2027-01-01,{ROOT}two
3,1,4,Cat Collector,Normal,0.29,market,2027-01-01,{ROOT}three
4,1,5,Another Cat,Normal,0.01,low_ask,2027-01-01,{ROOT}four
5,1,6,Blank Cat,Normal,,,,{ROOT}five
"""


class Deck(unittest.TestCase):
    def test_choose(self):
        read = Mock(return_value=CSV)
        result = price("4x Cat Collector\n24 Plains\n2 Cat Collector", read, DAY)
        read.assert_called_once_with("mtg-foundations")
        self.assertEqual(result["coverage"], "6/30")
        self.assertEqual(result["subtotalUsdCents"], 174)
        land = result["lines"][1]
        self.assertEqual(land["status"], "ambiguous")
        self.assertIsNone(land["lineUsdCents"])
        self.assertEqual(len(land["choices"]), 2)
        fixed = price("24 plains #282", read, DAY)
        self.assertEqual(fixed["coverage"], "24/24")
        self.assertEqual(fixed["subtotalUsdCents"], 840)

    def test_no_false_prices(self):
        result = price("1 Cat\n2 Another Cat\n1 Plains #4\n1 Blank Cat", lambda _: CSV, DAY)
        self.assertEqual(result["coverage"], "0/5")
        self.assertIsNone(result["subtotalUsdCents"])
        self.assertEqual([r["status"] for r in result["lines"]],
                         ["unmatched", "not_market", "unmatched", "missing"])
        stale = price("4 Cat Collector", lambda _: CSV, date(2027, 1, 9))
        self.assertIsNone(stale["subtotalUsdCents"])

    def test_invalid(self):
        read = Mock()
        for text in ("", "0 Plains", "24 Plains #?", "2 Plains\n" * 251):
            with self.assertRaises(ValueError):
                price(text, read, DAY)
        read.assert_not_called()
