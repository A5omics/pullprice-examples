import unittest
from unittest.mock import patch
from collections import defaultdict
from decimal import Decimal

import japanese_patterns as jp


class Patterns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = jp.directory()

    def test_directory_and_all_comparisons(self):
        self.assertEqual(len(self.cards), 1653)
        groups = defaultdict(list)
        for c in self.cards.values():
            groups[c["set"], c["number"]].append(c)
        self.assertEqual(len(groups), 795)
        valid = rejected = 0
        for rows in groups.values():
            for i, a in enumerate(rows):
                for b in rows[i+1:]:
                    ids = [a["product"], b["product"]]
                    if set(ids) == {636628, 637303} or set(ids) & {604644, 604645}:
                        with self.assertRaises(ValueError):
                            jp.compare(self.cards, ids)
                        rejected += 1
                        continue
                    for order in (ids, ids[::-1]):
                        out = jp.compare(self.cards, order)
                        self.assertEqual([x["product"] for x in out["cards"]], order)
                        self.assertTrue(out["comparisonPreview"].endswith(
                            f'product={order[0]}&compare={order[1]}'))
                    valid += 1
        self.assertEqual((valid, rejected), (1252, 5))

    def test_number_collision_and_search_scope(self):
        self.assertEqual(jp.search(self.cards, "075/086", "sv11w")["pairs"], [])
        self.assertEqual(jp.search(self.cards, "001/086")["matches"], 6)
        self.assertEqual(jp.search(self.cards, "001/086", "sv11b")["matches"], 3)
        self.assertEqual(jp.search(self.cards, "Fan Rotom #131/187")["matches"], 3)
        self.assertEqual(jp.search(self.cards, "Pikachu #025/165", "sv2a")["matches"], 3)
        self.assertTrue(jp.search(self.cards, "Poké Ball Pattern")["truncated"])
        for query in ["", "#", "25/165", "Fan Rotom #131", "##131/187"]:
            with self.assertRaises(ValueError):
                jp.search(self.cards, query)

    def test_invalid_selection_stays_local(self):
        with patch("pullprice.get_history") as fetch:
            for pair in [[True, 602547], [604599, 604599], [604599, 566726], [637092, 637236],
                         [604599, 999999999], [636628, 637303], [604644, 602646]]:
                with self.assertRaises(ValueError):
                    jp.compare(self.cards, pair, True)
            fetch.assert_not_called()

    def rows(self):
        return [dict(cardId=c["cardId"], tcgplayerProductId=pid, game=jp.GAME, name=c["title"],
                     printing=c["printing"], days=30, points=[])
                for pid in (604599, 602547) for c in [self.cards[pid]]]

    def test_no_filling_gaps_or_null_averages(self):
        rows = self.rows()
        def point(day, usd):
            return dict(date=f"2026-12-{day}", usd=usd, observed=True)
        rows[0]["points"] = [point(15, Decimal("1.02")), point(16, None), point(18, Decimal("1.99"))]
        rows[1]["points"] = [point(16, Decimal("0.45")), point(18, Decimal("0.79"))]
        with patch("pullprice.get_history", return_value=rows) as fetch:
            data = jp.compare(self.cards, [604599, 602547], True)["history"]
            fetch.assert_called_once_with([604599, 602547], days=30, observed_only=True)
        self.assertEqual(data["sharedDates"], 1)
        self.assertEqual(data["observations"], [2, 2])
        self.assertEqual([r["averages"] for r in data["rows"]],
                         [["1.02", None], [None, "0.45"], ["1.99", "0.79"]])

    def test_reject_changed_or_missing_identity(self):
        for key, bad in [("game", "pokemon"), ("cardId", None), ("name", "Other"),
                         ("printing", "Normal"), ("tcgplayerProductId", 602547), ("days", 7)]:
            rows = self.rows()
            rows[0][key] = bad
            with patch("pullprice.get_history", return_value=rows), self.assertRaises(ValueError):
                jp.compare(self.cards, [604599, 602547], True)
