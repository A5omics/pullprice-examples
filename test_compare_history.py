import json
from decimal import Decimal
from pathlib import Path
import unittest
from unittest.mock import patch

import compare_history as ch


def point(day, usd, observed=True):
    return dict(date=f"2027-01-{day:02d}", usd=Decimal(usd) if usd else None, observed=observed)


class Compare(unittest.TestCase):
    def setUp(self):
        self.cards = json.loads(Path(__file__).with_name("nami.json").read_text())
        self.rows = [dict(c, tcgplayerProductId=c["productId"], points=[]) for c in self.cards]
        self.rows[0]["points"] = [point(1, "0.10"), point(2, "9", False), point(3, None), point(4, "5")]
        self.rows[1]["points"] = [point(1, "0.30"), point(2, "1"), point(3, "2"), point(5, "7")]

    @patch("compare_history.get_history")
    def test_align(self, fetch):
        fetch.return_value = self.rows
        report = ch.compare(self.cards)
        fetch.assert_called_once_with([527035, 454534], days=30, observed_only=True)
        self.assertEqual(report["observedDaysWithAverage"], [2, 4])
        self.assertEqual(report["sharedDays"], 1)
        self.assertEqual(report["daily"], [dict(date="2027-01-01", firstUsd="0.10",
                                                secondUsd="0.30", secondMinusFirstUsd="0.20")])
        fetch.return_value = self.rows[::-1]
        self.assertEqual(ch.compare(self.cards[::-1])["daily"][0]["secondMinusFirstUsd"], "-0.20")

    @patch("compare_history.get_history")
    def test_no_overlap(self, fetch):
        self.rows[1]["points"] = [point(5, "1")]
        fetch.return_value = self.rows
        self.assertEqual(ch.compare(self.cards)["daily"], [])

    @patch("compare_history.get_history")
    def test_mismatch(self, fetch):
        for k in ["cardId", "tcgplayerProductId", "game", "printing"]:
            fetch.return_value = [self.rows[0], {**self.rows[1], k: None}]
            with self.assertRaises(ValueError):
                ch.compare(self.cards)
        fetch.return_value = self.rows[:1]
        with self.assertRaises(ValueError):
            ch.compare(self.cards)

    @patch("compare_history.get_history")
    def test_invalid_before_request(self, fetch):
        a, b = self.cards
        for cards in [[], [a], [a,b,b], [a,None], [a,dict(b, productId=True)],
                      [a,dict(b, cardId=a["cardId"])], [a,dict(b, productId=a["productId"])]]:
            with self.assertRaises(ValueError):
                ch.compare(cards)
        fetch.assert_not_called()

    @patch("compare_history.get_history")
    def test_offline(self, fetch):
        report = ch.sample()
        fetch.assert_not_called()
        self.assertEqual(report["sharedDays"], 16)
        self.assertEqual(report["daily"][-1]["date"], "2026-12-29")
        self.assertEqual(report["daily"][-1]["secondMinusFirstUsd"], "-4.68")
