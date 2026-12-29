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
