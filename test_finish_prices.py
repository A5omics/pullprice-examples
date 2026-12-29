import csv
from datetime import date, timedelta
from decimal import Decimal
import io
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import finish_prices as app

UID = "d143dae0-abe3-452d-83cd-20cfc7aa7cc1"
OTHER = "7bfed42c-90e1-4f18-b01c-cecfa82e8885"
TODAY = date(2026, 12, 29)
NORMAL = dict(printing="Normal", market=Decimal("0.18"), asOf="2026-12-29")
FOIL = dict(printing="Reverse Holofoil", market=Decimal("0.26"), asOf="2026-12-28")
MARKET = dict(currency="USD", source="tcgcsv_tcgplayer", printing="Normal", price=Decimal("0.18"),
              basis="market", asOf="2026-12-29")
CARD = dict(id=UID, name="Abra", tcgplayerProductId=516268, game="pokemon",
            collectorNumber="063/165", set={"code": "mew-23237"}, market=MARKET, prices=[NORMAL, FOIL])
ROWS = [(UID, 516268, "Normal", 1), (UID, 516268, "Reverse Holofoil", 2)]


def price(**changes):
    return app.price(dict(CARD, **changes), 516268, "reverse  HOLOFOIL", TODAY)


class FinishTests(unittest.TestCase):
    def test_exact_match_and_missing(self):
        self.assertEqual(price(), ("quoted", FOIL["asOf"], Decimal("0.26")))
        self.assertEqual(price(prices=[NORMAL])[0], "missing_finish")
        self.assertEqual(price(prices=[FOIL, FOIL])[0], "ambiguous_finish")
        self.assertEqual(price(tcgplayerProductId=42)[0], "product_mismatch")
        self.assertEqual(price(market=dict(MARKET, currency="EUR"))[0], "unverified_source")

    def test_ask_and_fallback_excluded(self):
        for invalid in [None, 0, -1, True, Decimal("0.001"), Decimal("NaN")]:
            self.assertEqual(price(prices=[NORMAL, dict(FOIL, market=invalid, low=1)])[2], None)
        self.assertEqual(price(prices=[FOIL])[0], "unverified_market")
        for basis in ["market", "low_ask", "unspecified"]:
            card = dict(CARD, market=dict(MARKET, basis=basis), prices=[NORMAL])
            value = app.price(card, 516268, "Normal", TODAY)[2]
            self.assertEqual(value, NORMAL["market"] if basis == "market" else None)

    def test_printing_date(self):
        for age, state in [(7, "quoted"), (8, "too_old"), (-1, "invalid_date")]:
            stamp = (TODAY - timedelta(days=age)).isoformat()
            self.assertEqual(price(prices=[NORMAL, dict(FOIL, asOf=stamp)])[0], state)
        self.assertEqual(price(prices=[NORMAL, dict(FOIL, asOf=None)])[0], "invalid_date")

    @patch.object(app.api, "_token", return_value="offline")
    @patch.object(app.api, "_request")
    def test_single_request_and_csv(self, request, token):
        request.return_value = dict(data=[dict(CARD, name="=unsafe")], total=1, missing=[])
        with patch.object(app, "datetime") as clock:
            clock.now.return_value.date.return_value = TODAY
            text, summary = app.report(ROWS)
        request.assert_called_once()
        params = parse_qs(urlsplit(request.call_args.args[0]).query)
        self.assertEqual(params, {"ids": [UID], "fields": [app.FIELDS]})
        rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(rows[0]["name"], "'=unsafe")
        self.assertEqual(rows[1]["line_usd"], "0.52")
        self.assertIn("USD 0.70", summary)

    @patch.object(app.api, "_token", return_value="offline")
    @patch.object(app.api, "_request")
    def test_bad_batches_and_missing(self, request, token):
        for data, missing in [([], []), ([CARD, CARD], []), ([CARD], [UID]), ([], [OTHER])]:
            request.return_value = dict(data=data, total=len(data), missing=missing)
            with self.assertRaises(app.api.PullPriceError):
                app.report(ROWS)
        request.return_value = dict(data=[], total=0, missing=[UID])
        text, summary = app.report(ROWS)
        self.assertIn("unavailable", summary)
        self.assertTrue(all(r["status"] == "missing_card" and not r["line_usd"]
                            for r in csv.DictReader(io.StringIO(text))))

    def test_validation(self):
        header = ",".join(app.HEADER) + "\n"
        valid = UID + ",516268,Normal,1\n"
        for body in ["", "bad", valid.replace("Normal", ""), valid.replace(",1\n", ",0\n"),
                     valid + valid.replace("516268", "1"),
                     "".join(valid.replace(UID[:8], f"{n:08x}") for n in range(101))]:
            with self.assertRaises(ValueError):
                app.load(io.StringIO(header + body))

    @patch.object(app.api, "find_printings")
    def test_confirm_shared_product_by_card(self, find):
        find.return_value = [CARD, dict(CARD, id=OTHER)]
        source = "game,set_code,collector_number,quantity,printing\n" + "pokemon,mew-23237,063/165,2,Reverse Holofoil\n" * 2
        data = app.resolve(io.StringIO(source), lambda _: OTHER, lambda _: None)
        find.assert_called_once_with("pokemon", "mew-23237", "063/165")
        self.assertEqual(app.load(io.StringIO(data)), [(OTHER, 516268, "Reverse Holofoil", 2)] * 2)
        for answer in ["", "516268"]:
            with self.assertRaises(ValueError):
                app.resolve(io.StringIO(source), lambda _: answer, lambda _: None)
