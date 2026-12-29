import io
import unittest
from unittest.mock import patch

import collector_import as app
import watchlist

ROW = "pokemon,bs-604,004/102,2,Holofoil"
CARD = dict(id="a", tcgplayerProductId=123, game="pokemon", set={"code": "bs-604"},
            collectorNumber="004/102", name="Test", prices=[{"printing": "Holofoil"}])
QUOTE = dict(id="a", tcgplayerProductId=123, game="pokemon", setCode="bs-604",
             collectorNumber="004/102", printing="Holofoil", status="no_quote", price=None)


def read(*lines):
    return app.read_list(io.StringIO(",".join(app.HEADER) + "\n" + "\n".join(lines)))


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.find = patch.object(app.api, "find_printings", return_value=[CARD]).start()
        self.quote = patch.object(app.api, "get_quotes", return_value=[QUOTE]).start()
        self.addCleanup(patch.stopall)

    def run_list(self, answer="123", *lines):
        return app.convert(read(*(lines or [ROW])), lambda _: answer, lambda _: None)

    def test_input(self):
        for lines in [[], [ROW] * 101, [ROW + ",extra"], [ROW.replace("2,2,", "2,0,")],
                      [ROW.replace("Holofoil", "=X")], [ROW.replace("pokemon", "a@b.com")]]:
            with self.assertRaises(ValueError):
                read(*lines)
        self.find.assert_not_called()

    def test_round_trip_without_price(self):
        data = self.run_list("123", ROW, ROW)
        self.find.assert_called_once_with("pokemon", "bs-604", "004/102")
        self.quote.assert_called_once_with([123])
        self.assertEqual(watchlist.load_csv(io.StringIO(data)), {(123, "holofoil"): (4, "Holofoil")})

    def test_review_required(self):
        for answer in ["", "999"]:
            with self.assertRaises(ValueError):
                self.run_list(answer)
        for cards in [[], [dict(CARD, tcgplayerProductId=None)], [CARD, dict(CARD, id="b")],
                      [dict(CARD, prices=[dict(printing="Normal")])]]:
            self.find.return_value = cards
            with self.assertRaises(ValueError):
                self.run_list()
        self.quote.assert_not_called()

    def test_identity_drift(self):
        for field in ("id", "game", "setCode", "collectorNumber", "printing", "tcgplayerProductId"):
            self.quote.return_value = [{**QUOTE, field: "changed"}]
            with self.assertRaises(ValueError):
                self.run_list()

    def test_variant_selection(self):
        self.find.return_value = [CARD, dict(CARD, id="b", tcgplayerProductId=456)]
        self.quote.return_value = [dict(QUOTE, id="b", tcgplayerProductId=456)]
        self.assertIn("456,2,Holofoil", self.run_list("456"))
