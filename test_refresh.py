"""Conditional inventory checks with synthetic HTTP and a controlled UTC clock."""
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import gzip
import io
import json
import os
import unittest

from test_finish_prices import app, CARD, ROWS, TODAY, OTHER


def payload(cards=(CARD,)):
    return json.dumps(dict(total=len(cards), data=cards, missing=[]), default=float).encode()


def response(data, status=200, tag=None):
    r = io.BytesIO(gzip.compress(data) if status == 200 else b"")
    r.status = status
    r.getheader = {"ETag": tag or app._tag(data), "Content-Encoding": "gzip"}.get
    return r


class Refresh(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"PULLPRICE_KEY": "offline-key"}).start()
        self.conn = patch.object(app.api, "HTTPSConnection").start().return_value
        self.clock = patch.object(app, "datetime").start().now.return_value
        self.clock.date.return_value = TODAY

    def read(self, reply, rows=ROWS):
        self.conn.getresponse.return_value = reply
        return app.report(rows, self.folder)

    def headers(self):
        return self.conn.request.call_args.kwargs["headers"]

    def test_unchanged_data_reprices_and_expires(self):
        raw = payload()
        _, summary = self.read(response(raw))
        self.assertIn("USD 0.70", summary)
        self.assertNotIn("If-None-Match", self.headers())
        file, = self.folder.iterdir()
        self.assertNotIn(b"offline-key", file.read_bytes())
        self.assertNotIn(b"quantity", file.read_bytes())
        self.assertEqual(file.stat().st_mode & 0o077, 0)
        self.clock.date.return_value = TODAY + timedelta(days=6)
        row = (*ROWS[1][:3], 4)
        _, summary = self.read(response(raw, 304), [row])
        self.assertEqual(self.headers()["If-None-Match"], app._tag(raw))
        self.assertIn("USD 1.04", summary)
        self.clock.date.return_value = TODAY + timedelta(days=7)
        output, summary = self.read(response(raw, 304), [row])
        self.assertIn("too_old", output)
        self.assertIn("unavailable", summary)
        self.assertEqual(self.conn.request.call_count, 3)

    def test_new_data_and_corruption(self):
        self.read(response(payload()))
        changed = payload([dict(CARD, prices=[CARD["prices"][0]])])
        output, _ = self.read(response(changed))
        self.assertIn("missing_finish", output)
        file, = self.folder.iterdir()
        self.assertTrue(file.read_bytes().endswith(changed))
        file.write_bytes(file.read_bytes()[:-2])
        self.read(response(payload()))
        self.assertNotIn("If-None-Match", self.headers())

    def test_failed_authorization_or_unverified_304_never_uses_old_data(self):
        raw = payload()
        with self.assertRaises(app.api.PullPriceError):
            self.read(response(raw, 304))
        self.read(response(raw))
        for r in [response(raw, 401), response(raw, 304, 'W/"other"'), response(payload([]))]:
            with self.assertRaises(app.api.PullPriceError):
                self.read(r)
        self.read(response(raw, 304))

    def test_order_independent_key_and_caller_order(self):
        other = (OTHER, 10, "Normal", 1)
        raw = payload([CARD, dict(CARD, id=OTHER, tcgplayerProductId=10)])
        self.read(response(raw), ROWS + [other])
        data, _ = self.read(response(raw, 304), [other] + ROWS)
        self.assertTrue(data.splitlines()[1].startswith(OTHER))
        self.assertEqual(len(list(self.folder.iterdir())), 1)
        self.read(response(payload()))
        self.assertNotIn("If-None-Match", self.headers())

    def test_default_stays_stateless(self):
        self.conn.getresponse.return_value = response(payload())
        self.assertIn("USD 0.70", app.report(ROWS)[1])
        self.assertNotIn("If-None-Match", self.headers())
        self.assertFalse(list(self.folder.iterdir()))
