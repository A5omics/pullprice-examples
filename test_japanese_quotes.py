from datetime import datetime, timezone
from decimal import Decimal
import unittest
from unittest.mock import patch

import japanese_quotes as jp


def batch(status="reference_only"):
    today = datetime.now(timezone.utc).date().isoformat()
    ref = dict(productId=672710, printing="Normal", basis="market", asOf="2026-01-01",
               source="tcgcsv_archive", price=Decimal("10.50"), currency="USD")
    row = dict(tcgplayerProductId=672710, game="pokemon-japan", setCode="quick-starter-gift-set-red-deck-24598",
               name="Magnemite", price=None, status=status, sourcePrice=None)
    if status == "reference_only":
        row["referenceQuote"] = ref
    elif status == "quoted":
        row.update(price=Decimal("1.29"), sourcePrice=Decimal("1.29"), printing="Normal", asOf=today, basis="market")
    return dict(total=1, quoted=int(status == "quoted"), data=[row], missing=[],
                currency="USD", marketOnly=True, maxAgeDays=7)


@patch.dict("os.environ", PULLPRICE_KEY="fixture")
class JapaneseQuotes(unittest.TestCase):
    def check(self, payload):
        with patch("pullprice._request", return_value=payload) as request:
            result = jp.report(["672710"])["cards"][0]
            request.assert_called_once_with("/v1/quotes?tcgplayer_ids=672710&max_age_days=7&market_only=true", "fixture")
            return result

    def test_archive_never_counts_as_current(self):
        for basis in ["market", "low_ask"]:
            data = batch()
            data["data"][0]["referenceQuote"]["basis"] = basis
            card = self.check(data)
            self.assertIsNone(card["currentMarket"])
            self.assertEqual(card["archive"]["usdCents"], 1050)
            self.assertEqual(card["archive"]["basis"], basis)

    def test_market_and_excluded_statuses(self):
        card = self.check(batch("quoted"))
        self.assertEqual(card["currentMarket"]["usdCents"], 129)
        self.assertIsNone(card["archive"])
        for status in ["no_quote", "too_old", "regional_only"]:
            card = self.check(batch(status))
            self.assertIsNone(card["currentMarket"])
            self.assertIsNone(card["archive"])
        self.assertEqual(self.check(dict(batch(), data=[], total=0, missing=[672710]))["status"], "unknown_product")

    def test_asking_price_is_never_a_market_value(self):
        for basis in ["low_ask", "mid_ask"]:
            data = batch("not_market")
            row = data["data"][0]
            row.update(printing="Normal", sourcePrice=Decimal("2.30"), basis=basis,
                       asOf=datetime.now(timezone.utc).date().isoformat())
            card = self.check(data)
            self.assertIsNone(card["currentMarket"])
            self.assertIsNone(card["archive"])
            self.assertEqual(card["currentAsk"]["usdCents"], 230)
            row["asOf"] = "2000-01-01"
            with self.assertRaises(jp.PullPriceError):
                self.check(data)

    def test_mixed_batch_in_requested_order(self):
        data = batch()
        data["missing"] = [609120]
        with patch("pullprice._request", return_value=data) as request:
            cards = jp.report(["609120", "672710"])["cards"]
        self.assertEqual(request.call_count, 1)
        self.assertEqual([r["status"] for r in cards], ["unknown_product", "reference_only"])

    def test_no_request_on_invalid_selection(self):
        with patch("pullprice._request") as request:
            for ids in [[], ["672710"]*2, ["672710","17"], ["0672710"], list(map(str, range(1,102)))]:
                with self.assertRaises(ValueError):
                    jp.report(ids)
            request.assert_not_called()

    def test_changed_product_or_invalid_archive(self):
        for key,value in [("productId",609120),("printing",""),("price",True),("price",Decimal("0.123")),
                          ("asOf","2999-01-01"),("asOf","2025-02-29"),("basis","sale"),("currency","EUR"),("source","other")]:
            data = batch()
            data["data"][0]["referenceQuote"][key] = value
            with self.assertRaises(jp.PullPriceError):
                self.check(data)
        for change in [dict(game="pokemon"),dict(name="Pikachu"),dict(setCode="other"),
                       dict(referenceQuote=None),dict(status="no_quote"),dict(sourcePrice=31)]:
            data = batch()
            data["data"][0].update(change)
            with self.assertRaises(jp.PullPriceError):
                self.check(data)
