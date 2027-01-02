from datetime import datetime, timezone
from decimal import Decimal
from io import StringIO
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import finish_history as app
from test_finish_prices import CARD, UID, ROWS, TODAY

POINT = dict(date="2026-12-29", avg=Decimal("0.26"), lane="raw", source="tcgcsv_tcgplayer", observed=True)
REPLY = dict(game="pokemon", printing="Normal", days=30, lane="raw", data=[POINT])


class HistoryTests(unittest.TestCase):
    def test_selection(self):
        prefix = "card_id,tcgplayer_id,printing,quantity\n"
        rows = app.selection(StringIO(prefix+f"{UID},516268,Normal,2\n{UID},516268,normal,3\n"))
        self.assertEqual(rows, [[UID, 516268, "Normal", 5]])
        with self.assertRaises(ValueError):
            app.selection(StringIO(prefix+"".join(f"{UID},516268,Foil {i},1\n" for i in range(21))))

    def test_data(self):
        def read(**extra):
            return app.validate(dict(REPLY, **extra), "pokemon", "Normal", 30, TODAY)
        self.assertEqual(read(data=[]), [])
        self.assertIsNone(read(data=[dict(POINT, avg=None)])[0]["averageUsd"])
        for bad in [dict(printing="Foil"), dict(game="magic"), dict(days=29), dict(data=[POINT, POINT]),
                    dict(lane="psa")]:
            with self.assertRaises(app.api.PullPriceError):
                read(**bad)
        for point in [dict(POINT, **changes) for changes in [
                {"date":"2026-12-30"}, {"date":"2026-11-29"}, {"avg":False}, {"observed":False},
                {"lane":"graded"}, {"source":"other"}, {"avg":Decimal("NaN")}]]:
            with self.assertRaises(app.api.PullPriceError):
                read(data=[point])

    def run_report(self, card=CARD, days=30, remaining=10):
        requests = []
        def request(path, key, **kwargs):
            requests.append(path)
            if path == "/v1/me":
                return dict(plan={"historyDays":30}, usage={"remaining":remaining})
            args = parse_qs(urlsplit(path).query)
            self.assertEqual(args["observed_only"], ["true"])
            finish = args["printing"][0]
            value = Decimal("0.18") if finish=="Normal" else Decimal("0.26")
            return dict(REPLY, printing=finish, data=[
                dict(POINT, date=datetime.now(timezone.utc).date().isoformat(), avg=value)])
        with patch.object(app.api, "_token", return_value="test"), patch.object(app.api, "_request", request), \
                patch.object(app.finishes, "cards_for", return_value={UID:card}):
            return app.history(ROWS, days), requests

    def test_same_product(self):
        report, calls = self.run_report()
        self.assertEqual(len(calls),3)
        self.assertIn("printing=Reverse+Holofoil",calls[-1])
        pair = app.paired(report)
        self.assertEqual(pair["printings"], ["Normal", "Reverse Holofoil"])
        self.assertEqual(pair["daily"][0]["secondMinusFirstUsd"], "0.08")
        report["series"][1]["points"][0]["averageUsd"] = None
        self.assertEqual(app.paired(report)["sharedDays"],0)

    def test_fail_closed(self):
        for card,reason in [(None,"missing_card"), (dict(CARD,tcgplayerProductId=7),"product_mismatch"),
                            (dict(CARD,prices=[]),"missing_finish"),
                            (dict(CARD,prices=CARD["prices"]*2),"ambiguous_finish")]:
            result,calls=self.run_report(card)
            self.assertEqual(calls,["/v1/me"])
            self.assertEqual(result["series"][0]["status"],reason)
            with self.assertRaises(ValueError):
                app.paired(result)
        for args in [dict(days=31),dict(remaining=2)]:
            with self.assertRaises(ValueError):
                self.run_report(**args)
