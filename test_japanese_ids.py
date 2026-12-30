from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from unittest.mock import patch

import japanese_ids as jp


class JapaneseIDs(unittest.TestCase):
    def test_both_directions_offline(self):
        rows = jp.directory()
        self.assertEqual(len(rows), 421)
        self.assertEqual(len({r["setCode"] for r in rows}), 116)
        with patch.object(jp, "get_quotes") as read:
            for i in range(0, len(rows), 100):
                group = rows[i:i+100]
                self.assertEqual(group, jp.report([c["tcgplayerProductId"] for c in group]))
                self.assertEqual(group, jp.report([c["cardmarketProductId"] for c in group], reverse=True))
            for ids in ([], [0], [573596]*2, list(range(101))):
                with self.assertRaises(ValueError):
                    jp.report(ids, live=True)
            read.assert_not_called()

    def test_separate_currencies(self):
        card = jp.report([573596])[0]
        row = dict(name=card["name"], setCode=card["setCode"], game="pokemon-japan",
                   tcgplayerProductId=573596, id=card["cardId"], collectorNumber="068/054",
                   status="too_old", sourcePrice=75, price=None)
        with patch.object(jp, "get_quotes", return_value=[row]) as read:
            item = jp.report([557270], reverse=True, live=True)[0]
            read.assert_called_once_with([573596], market_only=True, max_age_days=7)
            self.assertIsNone(item["tcgplayerMarket"])
            self.assertEqual(item["pullpriceStatus"], "too_old")
            row.update(status="quoted", price=75, printing="Holofoil", asOf="2026-12-23")
            self.assertEqual(jp.report([573596], live=True)[0]["tcgplayerMarket"]["usd"], "75")
            row.update(collectorNumber="069/054")
            with self.assertRaises(jp.PullPriceError):
                jp.report([573596], live=True)

    def test_guide(self):
        row = dict(idProduct=557270, idCategory=51, trend=3.42, avg30=3)
        with TemporaryDirectory() as d:
            p = Path(d)/"guide.json"
            def read(rows, stamp="2020-12-30T02:48:02+0100"):
                p.write_text(json.dumps(dict(version=1, createdAt=stamp, priceGuides=rows)))
                return jp.report([573596], guide=p)[0]["cardmarketProductTrend"]
            self.assertEqual(read([row])["eur"], "3.42")
            self.assertIsNone(read([]))
            for change in ({"avg30": 0}, {"trend": -1}, {"trend-holo": 1}, {"trend": True}):
                self.assertIsNone(read([dict(row, **change)]))
            for rows in ([row, row], [dict(row, idCategory=52)], [dict(row, currency="USD")]):
                with self.assertRaises(ValueError):
                    read(rows)
            with self.assertRaises(ValueError):
                read([row], "2999-01-01T00:00:00Z")
