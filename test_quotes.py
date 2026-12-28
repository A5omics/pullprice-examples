"""Offline, using only the standard library. Run python3 -m unittest test_quotes."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import io
import json
import unittest
from unittest.mock import patch

import pullprice


def day(age):
    return (datetime.now(timezone.utc).date() - timedelta(days=age)).isoformat()


def payload(ids=(1, 2), **kwargs):
    rows = [dict(tcgplayerProductId=n, status="quoted", price=1.25, sourcePrice=1.25,
                 asOf=day(7), basis="market") for n in reversed(ids)]
    return dict(dict(data=rows, total=len(rows), quoted=len(rows), marketOnly=True,
                     maxAgeDays=7, currency="USD", missing=[]), **kwargs)


class Response(io.BytesIO):
    def __init__(self, body=None, status=200, headers=None):
        super().__init__(json.dumps(body).encode())
        self.status = status
        self.getheader = (headers or {}).get


class Quotes(unittest.TestCase):
    def setUp(self):
        conn = patch.object(pullprice, "HTTPSConnection")
        pause = patch.object(pullprice.time, "sleep")
        self.https = conn.start()
        self.conn = self.https.return_value
        self.sleep = pause.start()
        self.addCleanup(conn.stop)
        self.addCleanup(pause.stop)

    def read(self, *responses, ids=(1, 2), **opts):
        self.conn.getresponse.side_effect = responses
        return pullprice.get_quotes(ids, key="offline", **opts)

    def test_dedupe_order_money_and_missing(self):
        doc = payload(missing=[3])
        doc["data"][0].update(price=9, sourcePrice=9)
        rows = self.read(Response(doc), ids=["001", 3, 2, 1])
        self.assertEqual([r["tcgplayerProductId"] for r in rows], [1, 3, 2])
        self.assertEqual([r["price"] for r in rows], [Decimal("1.25"), None, Decimal("9")])
        self.assertIsInstance(rows[-1]["price"], Decimal)
        self.assertEqual(rows[1]["status"], "unknown_product")
        self.https.assert_called_once_with("api.pull-price.com", timeout=20)
        method, path = self.conn.request.call_args.args
        self.assertEqual(method, "GET")
        self.assertEqual(path, "/v1/quotes?tcgplayer_ids=1,3,2&max_age_days=7&market_only=true")
        self.conn.close.assert_called_once()

    def test_no_fallback_to_source_price(self):
        for status in ("reference_only", "regional_only", "not_market", "no_quote",
                       "too_old", "invalid_date", "unspecified"):
            doc = payload(quoted=1)
            doc["data"][0].update(status=status, price=None)
            row = self.read(Response(doc))[1]
            self.assertIsNone(row["price"])
            self.assertEqual(row["status"], status)

    def test_asks_require_opt_in(self):
        doc = payload()
        doc["data"][1].update(basis="low_ask")
        with self.assertRaises(pullprice.PullPriceError):
            self.read(Response(doc))
        doc["marketOnly"] = False
        self.assertEqual(self.read(Response(doc), market_only=False)[0]["basis"], "low_ask")
        self.assertIn("market_only=false", self.conn.request.call_args.args[1])

    def test_no_silent_losses_or_price_substitutions(self):
        for change in ({"tcgplayerProductId": 1}, {"tcgplayerProductId": 3}, {"price": -1},
                       {"asOf": day(8)}, {"asOf": day(-1)}, {"asOf": "2026-02-30"},
                       {"basis": "unspecified"}, {"sourcePrice": 2}, {"status": "too_old"}):
            doc = payload()
            doc["data"][0].update(change)
            with self.subTest(change=change), self.assertRaises(pullprice.PullPriceError):
                self.read(Response(doc))
        for doc in (payload(currency="EUR"), payload(marketOnly=False), payload(maxAgeDays=9),
                    payload(missing=[1]), payload(quoted=0), payload([1]), {}):
            with self.assertRaises(pullprice.PullPriceError):
                self.read(Response(doc))

    def test_validates_all_input_before_calling(self):
        self.assertEqual(pullprice.get_quotes([]), [])
        for products in (["0"], [False], ["1234567890"], [-1], [1.2], [None], "7", ["1,2"], [*range(1, 102), "x"]):
            with self.assertRaises(ValueError):
                self.read(ids=products)
        for opts in ({"market_only": 0}, {"max_age_days": True}, {"max_age_days": -1}, {"max_age_days": 3651}):
            with self.assertRaises(ValueError):
                self.read(**opts)
        self.https.assert_not_called()

    def test_two_batches_and_no_partial_result_after_failure(self):
        items = range(1, 102)
        first = payload(range(1, 101))
        rows = self.read(Response(first), Response(payload([101])), ids=items)
        self.assertEqual(len(rows), 101)
        self.assertEqual(self.conn.request.call_count, 2)
        with self.assertRaisesRegex(pullprice.PullPriceError, "HTTP 403"):
            self.read(Response(first), Response(status=403), ids=items)

    def test_retries_burst_and_short_gateway_failure_only(self):
        rows = self.read(Response(status=429, headers={"Retry-After": "7", "X-Quota-Remaining": "20"}),
                         Response(status=503), Response(payload()))
        self.assertEqual(len(rows), 2)
        self.assertEqual(self.sleep.call_count, 2)
        self.assertGreaterEqual(self.sleep.call_args_list[0].args[0], 7)
        with self.assertRaises(pullprice.PullPriceError):
            self.read(*[Response(status=504) for _ in range(3)])
        self.assertEqual(self.conn.close.call_count, 6)

    def test_no_redirect_or_monthly_quota_retry(self):
        for status, headers in [(301, {"Location": "https://example.org"}), (401, {}),
                                (429, {"Retry-After": "2", "X-Quota-Remaining": "0"}),
                                (429, {}), (503, {"Retry-After": "900"})]:
            with self.assertRaisesRegex(pullprice.PullPriceError, "HTTP " + str(status)):
                self.read(Response(status=status, headers=headers))
        self.sleep.assert_not_called()

    def test_rejects_a_refresh_crossing_midnight(self):
        now = datetime.now(timezone.utc)
        with patch.object(pullprice, "datetime") as clock:
            clock.now.side_effect = [now, now + timedelta(days=1)]
            with self.assertRaisesRegex(pullprice.PullPriceError, "UTC date"):
                self.read(Response(payload()))
