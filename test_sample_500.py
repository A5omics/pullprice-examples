import unittest
from unittest.mock import patch
from urllib.parse import parse_qs
from sample_500 import sample
from test_watchlist import card, batch, NOW, ME
import watchlist


class SampleInventory(unittest.TestCase):
    def test_budget_with_a_partial_miss(self):
        ids = [product for product, _, _ in sample()]
        self.assertEqual(len(ids), 500)
        self.assertEqual(len(set(ids)), 500)
        requests = []

        def get(path):
            requests.append(path)
            if path == "me":
                return ME
            endpoint, query = path.split("?")
            self.assertEqual(endpoint, "quotes")
            params = parse_qs(query)
            group = list(map(int, params["tcgplayer_ids"][0].split(",")))
            self.assertEqual(len(group), 100)
            missing = [x for x in group if x == 999999999]
            return batch(*(card(x) for x in group if x not in missing), missing=missing)

        with patch.object(watchlist, "get", get), patch.object(watchlist, "today", return_value=NOW):
            cards, _ = watchlist.fetch_cards(ids, True, 30)
        self.assertEqual(requests[0], "me")
        self.assertEqual(len(requests), 6)
        self.assertEqual(set(cards), set(ids) - {999999999})
