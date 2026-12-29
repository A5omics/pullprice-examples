"""Check real gzip bytes and the uncompressed fallback with no network."""
from decimal import Decimal
import gzip
import io
import os
import unittest
from unittest.mock import patch

import pullprice
import watchlist

DATA = b'{"price": 0.26, "name": "Abra"}'
COMPRESSED = gzip.compress(DATA)


class Transfer(unittest.TestCase):
    def read(self, kind, raw, success):
        for module, error in [(pullprice, pullprice.PullPriceError), (watchlist, watchlist.ImportFailure)]:
            with self.subTest(client=module.__name__, encoding=kind), patch.dict(os.environ, {"PULLPRICE_KEY": "offline"}), patch.object(module, "HTTPSConnection") as make:
                conn = make.return_value
                response = io.BytesIO(raw)
                response.status = 200
                response.getheader = {"Content-Encoding": kind}.get
                conn.getresponse.return_value = response

                def run():
                    if module is pullprice:
                        return module._request("/v1/cards", "offline")
                    return module.get("quotes")

                if success:
                    self.assertEqual(run(), {"price": Decimal("0.26"), "name": "Abra"})
                else:
                    with self.assertRaisesRegex(error, "Failed to read PullPrice JSON"):
                        run()
                self.assertEqual(conn.request.call_args.kwargs["headers"]["Accept-Encoding"], "gzip")
                conn.close.assert_called_once()
                make.assert_called_once()

    def test_gzip(self):
        self.read("gzip", COMPRESSED, True)
        self.read("GZip", COMPRESSED, True)

    def test_uncompressed(self):
        self.read(None, DATA, True)
        self.read("identity", DATA, True)

    def test_reject_invalid_encoding(self):
        self.read("br", DATA, False)
        self.read("gzip", DATA, False)
        self.read("gzip", gzip.compress(b"not JSON"), False)

    def test_reject_incomplete_or_corrupt_gzip(self):
        self.read("gzip", COMPRESSED[:-4], False)
        self.read("gzip", COMPRESSED[:-8] + bytes(8), False)
        self.read("gzip", COMPRESSED[:10] + b"\xff" * 10, False)
