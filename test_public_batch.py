import unittest
from datetime import datetime, timezone
from unittest.mock import Mock
from mcp.public_batch import batch, reader

EDITION = "fab-part-the-mistveil"


def row(pid, price="0.31", basis="market"):
    stamp = datetime.now(timezone.utc).date().isoformat()
    return (f'{pid},1,MST001,"Nuu, Alluring Desire",Normal,{price},{basis},{stamp},'
            f'https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-{pid}')


def feed(*rows):
    return Mock(return_value="\r\n".join([reader["HEADER"], *rows]))


class PublicBatch(unittest.TestCase):
    def test_order_missing_and_unpriced(self):
        read = feed(row(551458), row(543928, "1.00", "low_ask"))
        result = batch(EDITION, [543928, 630870, 551458], read)
        read.assert_called_once_with(EDITION)
        self.assertEqual(result["missingProductIds"], [630870])
        self.assertEqual(result["matches"], 2)
        products = result["products"]
        self.assertEqual([p["tcgplayerProductId"] for p in products], [543928, 551458])
        self.assertEqual([p["marketUsdCents"] for p in products], [None, 31])
        self.assertEqual(products[0]["status"], "not_market")

    def test_ten_ids_use_one_download(self):
        ids = list(range(1, 11))
        read = feed(*(row(i) for i in reversed(ids)))
        self.assertEqual([p["tcgplayerProductId"] for p in batch(EDITION, ids, read)["products"]], ids)
        read.assert_called_once_with(EDITION)

    def test_reject_invalid_arguments_before_read(self):
        read = feed(row(551458))
        for ids in [[], [True], [1, 1], [1, 0], [1000000000], list(range(1, 12))]:
            with self.assertRaises(ValueError):
                batch(EDITION, ids, read)
        with self.assertRaises(ValueError):
            batch("other", [1], read)
        read.assert_not_called()

    def test_invalid_feed_does_not_return_partial_results(self):
        for read in (feed(), feed(row(1), row(2), row(2)), feed(row(1), row(3, "NaN"))):
            with self.assertRaises(ValueError):
                batch(EDITION, [1, 2], read)

    def test_one_parse_and_full_validation_even_after_all_matches(self):
        from unittest.mock import patch
        parse = reader["csv"].reader
        with patch.object(reader["csv"], "reader", wraps=parse) as parser:
            result = batch(EDITION, [2, 3, 1, 4], feed(row(1), row(2)))
            self.assertEqual(result["missingProductIds"], [3, 4])
            self.assertEqual(parser.call_count, 1)
        with self.assertRaises(ValueError):
            batch(EDITION, [1], feed(row(1), row(2, "NaN")))

    def test_no_mixed_query_or_invalid_list_before_download(self):
        read = feed(row(1))
        for params in [dict(product=1), dict(number="MST001"), dict(name="Nuu")]:
            with self.assertRaises(ValueError):
                reader["lookup"](EDITION, products=[1], read=read, **params)
        for bad in ("1", {1}, [1.0], [False], [0], []):
            with self.assertRaises(ValueError):
                reader["lookup"](EDITION, products=bad, read=read)
        read.assert_not_called()
