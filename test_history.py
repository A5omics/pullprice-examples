"""Offline checks. Run python3 -m unittest test_history."""
from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch

from pullprice import get_history, PullPriceError


def card(pid):
    return dict(tcgplayerProductId=pid, market=dict(currency="USD", price=1, basis="low_ask"),
                history=[dict(date="2026-01-02", avg=Decimal("1.15"), observed=True),
                         dict(date="2026-01-01", avg=1, observed=False)])


def batch(*ids, missing=None, days=30):
    return dict(currency="USD", lane="raw", days=days, data=[card(n) for n in ids], missing=missing or [])


class History(TestCase):
    def setUp(self):
        request = patch("pullprice._request")
        self.read = request.start()
        self.addCleanup(request.stop)

    def test_one_request_per_pair_and_chronological_prices(self):
        self.read.return_value = batch(2, 1)
        result = get_history(["002", 1, 2], days=90, key="test")
        self.read.assert_called_once_with("/v1/history?tcgplayer_ids=2,1&days=90", "test")
        self.assertEqual([r["tcgplayerProductId"] for r in result], [2, 1])
        self.assertEqual(result[0]["market"]["basis"], "low_ask")
        self.assertEqual([p["usd"] for p in result[0]["points"]], [Decimal("1"), Decimal("1.15")])
        self.assertEqual([p["observed"] for p in result[0]["points"]], [False, True])

    def test_sync_empty_is_distinct_from_unknown(self):
        doc = batch(2, missing=[1])
        doc["data"][0]["history"] = []
        self.read.return_value = doc
        rows = get_history([1, 2], days=30, since="2026-01-02", observed_only=True, key="test")
        self.read.assert_called_once_with(
            "/v1/history?tcgplayer_ids=1,2&days=30&since=2026-01-02&observed_only=true", "test")
        self.assertEqual([r["status"] for r in rows], ["unknown_product", "quoted"])
        self.assertEqual(rows[1]["points"], [])
        doc["data"][0]["history"] = card(2)["history"][:1]
        self.assertEqual(len(get_history([1, 2], since="2026-01-02", key="test")[1]["points"]), 1)

    def test_no_substitution_for_missing_usd(self):
        for name, expected in (("referenceQuote", "reference_only"), ("regionalQuote", "regional_only"),
                               (None, "no_quote")):
            doc = batch(1)
            row = doc["data"][0]
            row["market"]["price"] = None
            if name:
                row[name] = dict(price=3, currency="EUR" if name == "regionalQuote" else "USD")
            self.read.return_value = doc
            got = get_history([1], key="test")[0]
            self.assertEqual(got["status"], expected)
            self.assertIsNone(got["market"]["price"])
            self.assertEqual(len(got["points"]), 2)

    def test_large_collection_checks_quota_before_pages(self):
        account = dict(plan=dict(historyBatchSize=2, historyDays=30), usage=dict(remaining=2))
        self.read.side_effect = [account, batch(2, 1), batch(3)]
        self.assertEqual(len(get_history([1, 2, 3], days=90, key="test")), 3)
        self.assertEqual([c.args[0] for c in self.read.call_args_list],
                         ["/v1/me", "/v1/history?tcgplayer_ids=1,2&days=30", "/v1/history?tcgplayer_ids=3&days=30"])
        for bad in (dict(account, usage=dict(remaining=1)), {}, None):
            self.read.side_effect = [bad]
            with self.assertRaises(PullPriceError):
                get_history([1, 2, 3], key="test")
        self.read.side_effect = [dict(account, plan=dict(historyBatchSize=50, historyDays=None)),
                                 batch(1, 2, 3, days=90)]
        self.assertEqual(len(get_history([1, 2, 3], days=90, key="test")), 3)

    def test_incomplete_and_invalid_data_fails_closed(self):
        for doc in (batch(), batch(2), batch(1, 1), batch(1, missing=[1]), batch(1, days=90),
                    dict(batch(1), currency="EUR"), dict(batch(1), lane="graded")):
            self.read.return_value = doc
            with self.assertRaises(PullPriceError):
                get_history([1], key="test")
        for bad in (dict(avg="1"), dict(avg=0), dict(date="2026-02-30"), dict(observed=1),
                    dict(date="2026-01-01")):
            doc = batch(1)
            doc["data"][0]["history"][0].update(bad)
            self.read.return_value = doc
            with self.assertRaises(PullPriceError):
                get_history([1], key="test")
        self.read.return_value = batch(1)
        for opts in (dict(since="2026-01-02"), dict(observed_only=True)):
            with self.assertRaises(PullPriceError):
                get_history([1], key="test", **opts)

    def test_invalid_input_before_network(self):
        self.assertEqual(get_history([]), [])
        for opts in (dict(days=True), dict(days=91), dict(observed_only=1), dict(since="2026-02-30"),
                     dict(since="2026-01-01&days=2"), dict(since="20260102")):
            with self.assertRaises(ValueError):
                get_history([1], key="test", **opts)
        self.read.assert_not_called()

    def test_retail_and_plan_caps_preserve_other_prices(self):
        doc = batch(1, missing=[2])
        row = doc["data"][0]
        row["market"]["price"] = None
        retail = dict(asOf="2026-12-26", currency="USD", basis="retail",
                      prices=[dict(source="manapool", finish="foil", price=Decimal("1.25"))])
        row["retailReference"] = retail
        self.read.return_value = doc
        items = get_history([1, 2], days=90, key="test")
        self.assertEqual(items[0]["status"], "retail_only")
        self.assertIsNone(items[0]["market"]["price"])
        self.assertEqual(items[0]["retailReference"], retail)
        for item in items:
            self.assertEqual((item["requestedDays"], item["days"], item["windowLimited"]), (90, 30, True))
        row["regionalQuote"] = dict(currency="EUR", price=2)
        item = get_history([1, 2], days=30, key="test")[0]
        self.assertEqual(item["status"], "regional_only")
        self.assertFalse(item["windowLimited"])
        self.assertEqual(item["retailReference"], retail)
        for invalid in [dict(asOf="2026-02-31"), dict(currency="EUR"), dict(prices=[]),
                        dict(prices=[dict(price=2)]), dict(basis="market")]:
            row["retailReference"] = dict(retail, **invalid)
            with self.assertRaises(PullPriceError):
                get_history([1, 2], key="test")

    def test_preflight_preserves_original_request(self):
        self.read.side_effect = [dict(plan=dict(historyDays=30, historyBatchSize=2), usage=dict(remaining=2)),
                                 batch(1, 2), batch(3)]
        for row in get_history([1, 2, 3], days=90, key="test"):
            self.assertEqual((row["requestedDays"], row["days"], row["windowLimited"]), (90, 30, True))
