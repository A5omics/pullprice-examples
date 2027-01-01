import unittest
from datetime import date, timedelta
from decimal import Decimal
from compare_feed import compare, compare_low

DAY = date(2027, 1, 1)
CARD = dict(tcgplayerProductId=1, printing="Foil")
ROW = dict(CARD, status="quoted", marketUsdCents=101, basis="market", asOf=str(DAY))
FEED = dict(productId=1, subTypeName="Foil", marketPrice=Decimal("1.01"), lowPrice=Decimal("0.95"))
POINT = dict(date=str(DAY), observed=True, min=Decimal("0.95"))


class CompareFeed(unittest.TestCase):
    def test_date_and_price_are_independent(self):
        check = compare(CARD, [ROW], [FEED], DAY - timedelta(days=1), DAY)
        self.assertEqual(check["priceCheck"], "match")
        self.assertEqual(check["sameDateCheck"], "excluded")
        self.assertEqual(compare(CARD, [ROW], [FEED], DAY, DAY)["sameDateCheck"], "match")
        self.assertEqual(compare(CARD, [ROW], [dict(FEED, marketPrice=1)], DAY, DAY)["sameDateCheck"], "different")

    def test_no_fallback_or_guess(self):
        for feed in [[], [FEED, FEED], [dict(FEED, subTypeName="Normal")], [dict(FEED, marketPrice=None)]]:
            self.assertEqual(compare(CARD, [ROW], feed, DAY, DAY)["priceCheck"], "excluded")
        for row in [dict(ROW, basis="low_ask"), dict(ROW, printing="Normal"), dict(ROW, asOf="2026-12-31")]:
            self.assertEqual(compare(CARD, [row], [FEED], DAY, DAY)["priceCheck"], "excluded")
        for invalid in [None, DAY + timedelta(days=1), DAY - timedelta(days=2)]:
            self.assertEqual(compare(CARD, [ROW], [FEED], invalid, DAY)["priceCheck"], "excluded")

    def test_low_uses_exact_observed_date(self):
        def check(points):
            return compare_low(CARD, [dict(CARD, history=points)], [FEED], DAY, DAY)
        self.assertEqual(check([POINT]), "match")
        self.assertEqual(check([dict(POINT, min=1)]), "different")
        self.assertEqual(check([dict(POINT, min=None)]), "missing_low")
        for points in [[], [POINT, POINT], [dict(POINT, observed=False)], [dict(POINT, date="2026-12-31")]]:
            self.assertEqual(check(points), "no_unique_observation")
