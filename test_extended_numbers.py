"""Check the literal collector number in both directions."""
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

import find_card
from test_find_card import ARGS, CARD, page


class ExtendedNumbers(unittest.TestCase):
    @patch.object(find_card.api, "_request")
    def test_literal_round_trip(self, request):
        for value in ["WXDi-CP01-045[EN]", "1/116 | 2BET", "ESD04-005+", "V-MB01/028EN_B",
                      "/99", "BFA-076/*", "ST2-011 (AxO)", "G-BT08/Re:01EN"]:
            request.return_value = page(dict(CARD, collectorNumber=value))
            result = find_card.search(**ARGS, number=value)
            path, _ = request.call_args.args
            self.assertEqual(parse_qs(urlsplit(path).query)["collector_number"], [value])
            self.assertEqual(result["data"][0]["collectorNumber"], value)
            request.return_value = page(dict(CARD, collectorNumber=value + "A"))
            with self.assertRaises(find_card.api.PullPriceError):
                find_card.lookup(**ARGS, number=value, card_id=CARD["id"])

    @patch.object(find_card.api, "_request")
    def test_reject_locally(self, request):
        for value in ["", "pp_test_1234", "https://example.org", "1\tR", " 4", "+", "A"*51, "04\n"]:
            with self.assertRaises(ValueError):
                find_card.search(**ARGS, number=value)
        request.assert_not_called()

    @patch.object(find_card.api, "_request")
    def test_title_and_number_together(self, request):
        title = "Alice of Light // Alice of Shadow"
        card = dict(CARD, name=title, collectorNumber="BFA-076/*")
        other = dict(card, id="00000000-0000-0000-0000-000000000001", name=title + " (Full Art)")
        request.return_value = page(other, card)
        args = dict(ARGS, name="Alice", number="BFA-076/*", exact_title=title)
        result = find_card.search(**args)
        self.assertEqual(result["candidateTotal"], 2)
        self.assertEqual([r["id"] for r in result["data"]], [card["id"]])
        self.assertNotIn("Shadow", request.call_args.args[0])
        with self.assertRaises(ValueError):
            find_card.lookup(**args, card_id=other["id"])
        self.assertEqual(request.call_count, 2)
