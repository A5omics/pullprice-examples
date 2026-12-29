"""Offline checks of the conditional Python price watcher."""
from datetime import date, timedelta
from decimal import Decimal
import unittest
from unittest.mock import patch

from test_quotes import Response
from quote_watch import QuoteWatch, api

DAY = date(2026, 12, 29)
A = (551458, "68c81f5d-d6ae-465b-930a-6d7f7bc9baf2", "Normal")
B = (543928, "0c55c913-ca8e-4f1a-a552-fc1a89059cb0", "Cold Foil")
TAG = 'W/"' + 'a' * 43 + '="'


def quote(pin, price=1.15, **changes):
    pid, card, finish = pin
    return dict(dict(tcgplayerProductId=pid, id=card, printing=finish, price=price,
                     asOf=DAY.isoformat(), basis="market", status="quoted", sourcePrice=price), **changes)


def reply(*rows, missing=None, age=7, tag=TAG):
    return Response(dict(data=rows, missing=missing or [], marketOnly=True, currency="USD",
                         maxAgeDays=age, source="tcgcsv_tcgplayer", total=len(rows),
                         quoted=sum(r["status"] == "quoted" for r in rows)), headers={"ETag": tag})


class WatchTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        self.clock = patch("quote_watch.today", return_value=DAY).start()
        self.conn = patch.object(api, "HTTPSConnection").start().return_value
        self.watch = QuoteWatch([A, B])

    def read(self, response):
        self.conn.getresponse.return_value = response
        return self.watch.refresh(key="offline")

    def test_revalidation_keeps_order_and_ignores_caller_mutation(self):
        first = self.read(reply(quote(B), quote(A)))
        self.assertFalse(first["unchanged"])
        self.assertIsNone(first["data"][0]["change"])
        first["data"][0]["price"] = -5
        second = self.read(Response(status=304, headers={"ETag": TAG}))
        self.assertTrue(second["unchanged"])
        self.assertEqual([r["cardId"] for r in second["data"]], [A[1], B[1]])
        self.assertEqual(second["data"][0]["price"], Decimal("1.15"))
        self.assertEqual(second["data"][0]["change"], 0)
        self.assertEqual(self.conn.request.call_count, 2)
        self.assertEqual(self.conn.request.call_args.kwargs["headers"]["If-None-Match"], TAG)
        self.assertEqual(self.conn.request.call_args.args[1],
                         "/v1/quotes?tcgplayer_ids=551458,543928&max_age_days=7&market_only=true")

    def test_price_move_gap_and_recovery(self):
        self.read(reply(quote(A), quote(B)))
        rows = self.read(reply(quote(A, 0.31), missing=[B[0]]))["data"]
        self.assertEqual(rows[0]["change"], Decimal("-0.84"))
        self.assertEqual(rows[1]["status"], "unknown_product")
        self.assertIsNone(rows[1]["change"])
        recovered = self.read(reply(quote(A), quote(B, 20)))["data"][1]
        self.assertIsNone(recovered["change"])
        self.assertEqual(recovered["previousStatus"], "unknown_product")

    def test_wrong_card_or_finish_withholds_price(self):
        result = self.read(reply(quote(A, id=B[1]), quote(B, printing=A[2])))
        self.assertEqual(result["priced"], 0)
        self.assertEqual([r["status"] for r in result["data"]], ["card_mismatch", "printing_mismatch"])
        for row in result["data"]:
            self.assertIsNone(row["price"])
            self.assertIsNone(row["asOf"])

    def test_bad_responses_never_overwrite_the_last_good_snapshot(self):
        self.read(reply(quote(A), quote(B)))
        for invalid in [Response(status=401), Response(status=304, headers={"ETag": "wrong"}),
                        reply(quote(A)), reply(quote(A), quote(B, 1.111))]:
            with self.assertRaises(api.PullPriceError):
                self.read(invalid)
        self.assertEqual(self.read(reply(quote(A, 2), quote(B)))["data"][0]["change"], Decimal("0.85"))

    def test_cutoff_rechecked_even_on_304(self):
        self.watch = QuoteWatch([A], max_age_days=0)
        self.read(reply(quote(A), age=0))
        self.clock.return_value = DAY + timedelta(days=1)
        with self.assertRaises(api.PullPriceError):
            self.read(Response(status=304, headers={"ETag": TAG}))
        self.assertIn("max_age_days=0", self.conn.request.call_args.args[1])

    def test_invalid_and_duplicate_selections_before_request(self):
        for pins in [[], [A, A], [A, (2, A[1], "Normal")], [(1, "x", "Normal")],
                     [(1, A[1], "")], [(True, A[1], "Foil")]]:
            with self.assertRaises(ValueError):
                QuoteWatch(pins)
        for age in [-1, True, 8]:
            with self.assertRaises(ValueError):
                QuoteWatch([A], max_age_days=age)
        self.conn.request.assert_not_called()

    def test_one_hundred_products_in_one_request(self):
        pins = [(i, f"00000000-0000-0000-0000-{i:012}", "Normal") for i in range(1, 102)]
        with self.assertRaises(ValueError):
            QuoteWatch(pins)
        self.watch = QuoteWatch(pins[:100])
        result = self.read(reply(*(quote(p) for p in reversed(pins[:100]))))
        self.assertEqual(result["priced"], 100)
        self.assertEqual(self.conn.request.call_count, 1)
        self.assertEqual([r["tcgplayerProductId"] for r in result["data"]], list(range(1, 101)))

    def test_excludes_source_prices_and_skips_unrecognized_etags(self):
        rows = [quote(A, None, sourcePrice=4, basis="low_ask", status="not_market"),
                quote(B, None, sourcePrice=30, status="too_old")]
        first = self.read(reply(*rows, tag="unknown"))
        self.assertEqual(first["priced"], 0)
        self.assertTrue(all(r["price"] is None for r in first["data"]))
        second = self.read(reply(quote(A), quote(B)))
        self.assertNotIn("If-None-Match", self.conn.request.call_args.kwargs["headers"])
        self.assertTrue(all(r["change"] is None for r in second["data"]))
