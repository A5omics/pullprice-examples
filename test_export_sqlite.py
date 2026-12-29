"""Offline tests for export_sqlite.py."""
from contextlib import closing, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import bulk_export
from export_sqlite import ExportError, load

CARD = dict(card_id="12345678-1234-4567-8901-123456789abc", game_code="magic", name="Test",
            set_code="abc", collector_number="002", current_price_cents=150,
            rarity=None, image_url=None, price_date="2026-12-24T00:00:00.000Z")
PRICE = dict(card_id=CARD["card_id"], game_code="magic", price_lane="raw", source="example",
             printing=None, price_date="2026-12-24", avg_price="1.5000000000000000", min_price=None)


class ImportTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.database = self.root / "local.db"

    def export(self, kind, *pages):
        path = self.root / str(len(list(self.root.iterdir())))
        args = bulk_export.parse([kind, str(path), "--game", "magic", "--max-pages", str(len(pages))])
        streams = iter(pages)

        def fake_request(*_):
            for row in next(streams):
                yield (json.dumps(row) + "\n").encode()

        with redirect_stdout(StringIO()):
            bulk_export.run(args, "fake", fake_request)
        return path

    def query(self, sql):
        with closing(sqlite3.connect(self.database)) as db:
            return db.execute(sql).fetchall()

    def test_join_and_repeat_with_empty_first_page(self):
        cards = self.export("cards", [CARD, {"next": None}])
        prices = self.export("prices", [{"next": "abc"}], [PRICE, {"next": None}])
        for _ in range(2):
            self.assertEqual(load(self.database, [cards, prices]), {"cards": 1, "prices": 1})
        self.assertEqual(self.query("""SELECT collector_number, current_price_cents, cards.price_date,
            avg_price, min_price FROM cards JOIN prices USING(card_id, game_code)"""),
            [("002", 150, "2026-12-24", PRICE["avg_price"], None)])

    def test_overlaps_keep_printings_and_sources_separate(self):
        original = self.export("prices", [PRICE, dict(PRICE, printing="Foil"), dict(PRICE, printing=""),
                                         dict(PRICE, source="other"), {"next": None}])
        change = self.export("prices", [dict(PRICE, avg_price="2.00"), {"next": None}])
        load(self.database, [original, change])
        self.assertEqual(self.query("SELECT count(*) FROM prices"), [(4,)])
        self.assertEqual(self.query("SELECT avg_price FROM prices WHERE printing IS NULL AND source='example'"),
                         [("2.00",)])

    def test_incomplete_checkpoint_rejected(self):
        paused = self.export("cards", [CARD, {"next": "more"}])
        with self.assertRaises(ExportError):
            load(self.database, [paused])
        self.assertEqual(self.query("SELECT name FROM sqlite_master"), [])

    def test_missing_rows_roll_back_all_directories(self):
        old = self.export("cards", [CARD, {"next": None}])
        load(self.database, [old])
        change = self.export("cards", [dict(CARD, current_price_cents=None), {"next": None}])
        broken = self.export("prices", [PRICE, {"next": None}])
        (broken / "part-00000001/rows.ndjson").write_bytes(b"")
        with self.assertRaises(ExportError):
            load(self.database, [change, broken])
        self.assertEqual(self.query("SELECT current_price_cents FROM cards"), [(150,)])
        load(self.database, [change])
        self.assertEqual(self.query("SELECT current_price_cents FROM cards"), [(None,)])

    def test_no_float_rounding_or_invalid_dates(self):
        for updates in [dict(avg_price=0.1), dict(min_price="NaN"), dict(price_date="2026-02-31"),
                        dict(price_lane="psa"), dict(card_id="unknown")]:
            path = self.export("prices", [dict(PRICE, **updates), {"next": None}])
            with self.assertRaises((ValueError, ExportError)):
                load(self.database, [path])

    def test_leaves_unrelated_database_alone(self):
        with closing(sqlite3.connect(self.database)) as db:
            db.execute("CREATE TABLE inventory (id INTEGER)")
        with self.assertRaisesRegex(ExportError, "dedicated"):
            load(self.database, [self.export("cards", [CARD, {"next": None}])])
        self.assertEqual(self.query("SELECT name FROM sqlite_master"), [("inventory",)])


if __name__ == "__main__":
    unittest.main()
