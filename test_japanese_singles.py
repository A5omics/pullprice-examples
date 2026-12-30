import csv
import json
import unittest
from unittest.mock import patch
from japanese_singles import DIRECTORY, lookup_product, search


class JapaneseSingles(unittest.TestCase):
    def test_identifiers_and_sources(self):
        with DIRECTORY.open(encoding="utf-8", newline="") as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows), 367)
        self.assertEqual(len({row["tcgplayer_id"] for row in rows}), 367)
        self.assertEqual(len({row["set_code"] for row in rows}), 24)
        self.assertEqual(len({row["card_url"] for row in rows}), 367)
        for row in rows:
            self.assertRegex(row["tcgplayer_id"], r"^[1-9][0-9]{0,8}$")
            self.assertRegex(row["set_code"], r"^[a-z0-9-]+$")
            self.assertTrue(row["card_url"].startswith(
                "https://pull-price.com/cards/pokemon-japan/" + row["set_code"] + "/"))
            self.assertNotRegex(row["name"].lower(), r"box|deck|bundle|premium file")
            for value in row.values():
                self.assertNotRegex(value, r"^[=+@-]")

    @patch("socket.getaddrinfo", side_effect=AssertionError("offline"))
    def test_same_name_keeps_distinct_products_without_prices(self, _):
        pair = search("DUNSPARCE", exact=True)
        self.assertEqual(pair["matches"], 2)
        self.assertEqual(pair["comparisonPreview"],
                         "https://api.pull-price.com/try?via=github&product=609124&compare=617272")
        self.assertEqual([r["tcgplayerProductId"] for r in pair["candidates"]], [609124, 617272])
        self.assertNotIn('"price"', json.dumps(pair))
        single = search("Dunsparce", "dp2-25007")
        self.assertEqual(single["candidates"], pair["candidates"][:1])
        self.assertNotIn("comparisonPreview", single)

    def test_misses_and_ambiguity(self):
        self.assertEqual(search("Switch", exact=True)["matches"], 6)
        self.assertNotIn("comparisonPreview", search("Switch"))
        self.assertEqual(search("Time Space Distortion")["candidates"][0]["tcgplayerProductId"], 617293)
        self.assertGreater(search("Pikachu")["matches"], search("Pikachu", exact=True)["matches"])
        self.assertEqual(search("Pikachu", exact=True)["matches"], 3)
        self.assertEqual(search("missing")["candidates"], [])
        self.assertIn("finder", search("missing"))
        for name in ["", "---", "\n", "a" * 121]:
            with self.assertRaises(ValueError):
                search(name)
        with self.assertRaises(ValueError):
            search("Pikachu", "dp2")

    @patch("socket.getaddrinfo", side_effect=AssertionError("offline"))
    def test_product_is_never_replaced_by_a_namesake(self, _):
        with DIRECTORY.open(encoding="utf-8", newline="") as source:
            rows = list(csv.DictReader(source))
        collisions = set()
        count = 0
        for row in rows:
            result = lookup_product(row["tcgplayer_id"])
            self.assertEqual(result["match"]["tcgplayerProductId"], result["requestedId"])
            self.assertEqual(result["match"]["url"], row["card_url"])
            self.assertEqual([c["tcgplayerProductId"] for c in result["sameName"]],
                             [int(r["tcgplayer_id"]) for r in rows
                              if r["name"] == row["name"] and r != row])
            if result["sameName"]:
                collisions.add(row["name"])
                count += 1
            self.assertNotIn('"price"', json.dumps(result))
        self.assertEqual((len(collisions), count), (61, 148))

    def test_unknown_and_invalid_ids(self):
        miss = lookup_product("999999999")
        self.assertIsNone(miss["match"])
        self.assertEqual(miss["sameName"], [])
        self.assertIn("finder", miss)
        for value in ("", "0", "0609120", "609120\n", "６０９１２０", "1e6",
                      "1234567890", "https://example.com/609120", None):
            with self.assertRaises(ValueError):
                lookup_product(value)
