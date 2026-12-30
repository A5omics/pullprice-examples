"""Offline checks for the printing selection example."""
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import find_card as app

CARD = dict(id="b1b6bda2-caae-44bb-82c8-36b77d75905f", game="pokemon", name="Charizard ex",
            set={"code": "mew-23237", "name": "151"}, collectorNumber="199/165",
            rarity="Rare", tcgplayerProductId=517045, url=None)
OTHER = dict(CARD, id="00000000-0000-0000-0000-000000000001")
ARGS = dict(name="Charizard ex", game="pokemon", key="dummy-secret")


def page(*rows):
    return dict(limit=5, page=1, total=len(rows), data=list(rows))


class Search(unittest.TestCase):
    def setUp(self):
        mock = patch.object(app.api, "_request")
        self.request = mock.start()
        self.addCleanup(mock.stop)

    def test_search_only_never_auto_prices(self):
        for rows in [[], [CARD], [CARD, OTHER]]:
            self.request.reset_mock()
            self.request.return_value = page(*rows)
            result = app.lookup(**ARGS)
            self.assertEqual([c["id"] for c in rows], [c["id"] for c in result["data"]])
            self.request.assert_called_once()

    def test_paging_and_number(self):
        self.request.return_value = dict(page=2, limit=5, total=6,
                                         data=[dict(CARD, collectorNumber="004/102")])
        result = app.search(**ARGS, page=2, number="004/102", set_code="mew-23237")
        self.assertIsNone(result["nextPage"])
        path, token = self.request.call_args.args
        query = parse_qs(urlsplit(path).query)
        self.assertNotIn(token, path)
        self.assertEqual(query["collector_number"], ["004/102"])
        self.assertEqual(query["q"], ["Charizard ex"])
        self.assertNotIn("prices", query["fields"][0])

    def test_reject_before_request(self):
        for patch_args in [dict(page=0), dict(page=True), dict(number=4), dict(days=30),
                           dict(name="pp_live_secret"), dict(name=ARGS["key"]), dict(game="bad&foo")]:
            with self.assertRaises(ValueError):
                app.lookup(**{**ARGS, **patch_args})
        self.request.assert_not_called()

    def test_invalid_or_changed_candidates(self):
        for result in [page(CARD, CARD), page(dict(CARD, game="magic")),
                       page(dict(CARD, url="https://example.org/")), page(dict(CARD, tcgplayerProductId=True)),
                       dict(page(CARD), total=2)]:
            self.request.return_value = result
            with self.assertRaises(app.api.PullPriceError):
                app.search(**ARGS)

    def test_no_second_call_for_unconfirmed_selection(self):
        for row in [OTHER, dict(CARD, tcgplayerProductId=None)]:
            self.request.reset_mock()
            self.request.return_value = page(row)
            with self.assertRaises(ValueError):
                app.lookup(**ARGS, card_id=CARD["id"])
            self.request.assert_called_once()

    def test_quote_mismatch_and_excluded_ask(self):
        self.request.return_value = page(CARD)
        for selected in [CARD, OTHER]:
            row = dict(selected, setCode="mew-23237", status="not_market", sourcePrice=50, price=None)
            with patch.object(app.api, "get_quotes", return_value=[row]):
                result = app.lookup(**ARGS, card_id=CARD["id"])
                self.assertEqual(result["status"], "not_market" if selected == CARD else "printing_mismatch")
                self.assertIsNone(result["price"])
                self.assertNotIn("sourcePrice", result)

    def test_observations_and_free_cap(self):
        for selected in [CARD, OTHER]:
            row = dict(selected, setName="151", printing="Holofoil", market=dict(currency="USD", price=None),
                       history=[dict(date="2026-01-01", observed=True, avg=5)])
            reply = dict(currency="USD", lane="raw", days=30, data=[row], missing=[])
            self.request.side_effect = [page(CARD), reply]
            result = app.lookup(**ARGS, card_id=CARD["id"], days=90)
            if selected == CARD:
                self.assertEqual((result["days"], result["requestedDays"]), (30, 90))
                self.assertEqual(result["points"][0]["usd"], 5)
            else:
                self.assertEqual(result["status"], "printing_mismatch")
                self.assertFalse(result["points"])

    def test_exact_name_before_paging(self):
        for title in ["X", "Fire // Ice", "N", "100%", "Évoli", "A B C D E F G", "N"*300]:
            with self.subTest(title=title):
                row = dict(CARD, name=title)
                self.request.return_value = dict(page=2, limit=5, total=6, data=[row])
                found = app.lookup(title.lower(), "pokemon", exact=True, page=2, set_code="mew-23237",
                                   number="199/165", key=ARGS["key"])
                self.assertEqual(found["total"], 6)
                self.assertEqual(found["data"][0]["name"], title)
                path, token = self.request.call_args.args
                self.assertNotIn(token, path)
                self.assertEqual(parse_qs(urlsplit(path).query), dict(
                    exact_name=[title.lower()], game=["pokemon"], page=["2"], limit=["5"],
                    fields=[app.FIELDS], set=["mew-23237"], collector_number=["199/165"]))

    def test_exact_rejects_mixed_or_invalid(self):
        for title in ["", "//", " X", "X ", "A//B", "A //B", "A// B", "a@b", "www.a", "https://a",
                      "pp_test_sample", "Bearer a", "X\nY", "A"*301, None, ARGS["key"]]:
            with self.subTest(title=title), self.assertRaises(ValueError):
                app.lookup(title, "magic", key=ARGS["key"], exact=True)
        for options in [dict(exact=1), dict(exact=True, exact_title="Charizard ex")]:
            with self.assertRaises(ValueError):
                app.lookup(**ARGS, **options)
        self.request.assert_not_called()

    def test_exact_does_not_choose_a_printing(self):
        self.request.return_value = page(CARD, OTHER)
        result = app.lookup(**ARGS, exact=True)
        self.assertEqual([r["id"] for r in result["data"]], [CARD["id"], OTHER["id"]])
        self.request.assert_called_once()

    def test_wrong_title_prevents_history_even_with_matching_id(self):
        self.request.return_value = page(dict(CARD, name="Charizard ex (Full Art)"))
        with self.assertRaises(app.api.PullPriceError):
            app.lookup(**ARGS, exact=True, card_id=CARD["id"], days=30)
        self.request.assert_called_once()

    def test_literal_catalog_symbols_and_credential_guards(self):
        for title in ["Pikari @Ignister", "Madoka//Dub", "Bearer of Memory", "Island Bearer Francis",
                      "_____", "______", "MM:\\Copy", "100%", "Yami_Makina", "A…B"]:
            self.request.return_value = page(dict(CARD, name=title))
            self.assertEqual(app.search(title, "pokemon", key=ARGS["key"], exact=True)["data"][0]["name"], title)
            self.assertEqual(parse_qs(urlsplit(self.request.call_args.args[0]).query)["exact_name"], [title])
        for value in ["user@ignister.com", "//example.org", "some pp_live_abc", "Authorization: Bearer abc123456789"]:
            self.assertFalse(app.valid_title(value))
