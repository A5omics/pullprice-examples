from datetime import date
from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch

from uuid_prices import prices, api

A = "77946dc2-4d7c-4b7d-8b11-e3a1ce36c316"
B = "9f0a1519-ce0d-4b76-bfa0-49b5cfa1feb6"


def card(uid=A, **changes):
    market = dict(price=Decimal("1.23"), basis="market", source="tcgcsv_tcgplayer",
                  currency="USD", asOf="2026-12-23", printing="Holofoil")
    market.update(changes)
    return dict(id=uid, game="pokemon", name="Dodrio", tcgplayerProductId=565454, market=market)


def batch(*rows, missing=()):
    return dict(total=len(rows), data=list(rows), missing=list(missing))


class UuidPrices(TestCase):
    def setUp(self):
        clock = patch("uuid_prices._today", return_value=date(2026, 12, 30))
        clock.start()
        self.addCleanup(clock.stop)
        network = patch.object(api, "_request")
        self.request = network.start()
        self.addCleanup(network.stop)

    def test_one_request_and_selection_order(self):
        self.request.return_value = batch(card(), missing=[B])
        result = prices([B.upper(), A, B], key="test")
        self.request.assert_called_once_with("/v1/cards?ids=" + B + "," + A +
                                              "&fields=game,name,tcgplayerProductId,market", "test")
        self.assertEqual([x["status"] for x in result], ["missing", "quoted"])
        self.assertEqual([x["priceUSD"] for x in result], [None, Decimal("1.23")])

    def test_limits_before_network(self):
        ids = [f"{i:08x}" + A[8:] for i in range(101)]
        for invalid in ([], ids, [A + "&other"], [{"cardId": A}], [None]):
            with self.assertRaises(ValueError):
                prices(invalid, key="test")
        for limit in (True, 8, -1, 3.5):
            with self.assertRaises(ValueError):
                prices([A], max_age_days=limit, key="test")
        self.request.assert_not_called()
        self.request.return_value = batch(missing=ids[:100])
        self.assertEqual(len(prices(ids[:100], key="test")), 100)

    def test_no_unsafe_market_price(self):
        for changes, status in [
                ({"price": None}, "unpriced"), ({"price": 0}, "invalid_price"),
                ({"price": True}, "invalid_price"), ({"price": Decimal("NaN")}, "invalid_price"),
                ({"price": Decimal("1.235")}, "invalid_price"), ({"price": 50000}, "invalid_price"),
                ({"basis": "low_ask"}, "not_market"), ({"basis": "mid_ask"}, "not_market"),
                ({"basis": "unspecified"}, "not_market"), ({"printing": None}, "printing_mismatch"),
                ({"currency": "EUR"}, "other_source_or_currency"), ({"source": "archive"}, "other_source_or_currency"),
                ({"asOf": "2026-12-22"}, "too_old"), ({"asOf": "2026-12-31"}, "invalid_date"),
                ({"asOf": "20261230"}, "invalid_date")]:
            self.request.return_value = batch(card(**changes))
            row, = prices([A], key="test")
            self.assertEqual((row["status"], row["priceUSD"]), (status, None))

    def test_today_only(self):
        self.request.return_value = batch(card())
        self.assertEqual(prices([A], key="test", max_age_days=0)[0]["status"], "too_old")
        self.request.return_value = batch(card(price=2, asOf="2026-12-30"))
        self.assertEqual(prices([A], key="test", max_age_days=0)[0]["priceUSD"], Decimal(2))

    def test_inventory_constraints(self):
        item = dict(cardId=A, printing="Holofoil", game="pokemon", productId=565454, quantity=9)
        self.request.return_value = batch(card())
        for field, wrong, status in (("game", "magic", "game_mismatch"), ("productId", 123, "product_mismatch"),
                                     ("printing", "Normal", "printing_mismatch")):
            other = dict(item, **{field: wrong})
            row, = prices([other], key="test")
            self.assertEqual((row["status"], row["priceUSD"]), (status, None))
            with self.assertRaises(ValueError):
                prices([item, other], key="test")
        self.assertEqual(self.request.call_count, 3)
        self.assertEqual(len(prices([item, item], key="test")), 1)
        self.assertNotIn("quantity", self.request.call_args.args[0])

    def test_incomplete_or_conflicting_data(self):
        for bad in ({}, batch(), batch(card(B)), batch(card(), card()),
                    batch(card(), missing=[A]), dict(batch(card()), total=False)):
            self.request.return_value = bad
            with self.assertRaises(api.PullPriceError):
                prices([A], key="test")
