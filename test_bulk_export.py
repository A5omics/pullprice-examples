"""Run with python3 -m unittest test_bulk_export. No key or network needed."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from unittest.mock import patch

import bulk_export as bulk


def line(obj):
    return (json.dumps(obj) + "\n").encode()


def record(n):
    return line(dict(card_id=str(n), game_code="magic", current_price_cents=None))


def footer(value=None):
    return line(dict(next=value))


class TestDownload(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.args = bulk.parse(["cards", str(self.folder), "--game", "magic", "--page-size", "1"])

    def run_with(self, provider):
        with redirect_stdout(StringIO()):
            bulk.run(self.args, "fake_value", provider)

    def test_resume_after_interruption(self):
        calls = []

        def request(kind, query, key):
            calls.append((kind, dict(query)))
            self.assertEqual(key, "fake_value")
            if len(calls) == 1:
                return [record(1), footer("more")]
            if len(calls) == 2:
                return [record(2), line({"error": "export_interrupted"})]
            return [record(2), footer()]

        self.args.max_pages = 2
        with self.assertRaises(bulk.ExportError):
            self.run_with(request)
        self.assertEqual([p.name for p in self.folder.iterdir()], ["part-00000001"])
        self.run_with(request)
        self.run_with(request)
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[1][1]["cursor"], "more")
        self.assertEqual(calls[1], calls[2])
        rows = sorted(self.folder.glob("part-*/rows.ndjson"))
        self.assertEqual([f.read_bytes() for f in rows], [record(1), record(2)])
        for path in self.folder.glob("part-*/*"):
            self.assertNotIn("fake_value", path.read_text())

    def test_missing_or_invalid_footer_never_commits(self):
        for lines in [[], [record(1)], [record(1), b'{"next":null}'], [footer(), record(1)],
                      [record(1), footer("bad cursor")], [footer(), footer()],
                      [line({"error": "export_interrupted"})], [line(dict(card_id="1"))],
                      [b"not json\n"], [line(dict(card_id="1", game_code="other", current_price_cents=1))]]:
            with self.subTest(lines=lines), self.assertRaises((ValueError, bulk.ExportError)):
                self.run_with(lambda *_: lines)
            self.assertEqual(list(self.folder.iterdir()), [])

    def test_empty_prices_can_have_more_cards(self):
        self.args = bulk.parse(["prices", str(self.folder), "--updated-since", "2026-12-01", "--max-pages", "2"])

        def fetch(_, params, key):
            self.assertEqual(params["updated_since"], "2026-12-01")
            if "cursor" not in params:
                return [footer("more")]
            return [line(dict(card_id="test", avg_price="2.50")), footer()]

        self.run_with(fetch)
        self.assertEqual((self.folder / "part-00000001/rows.ndjson").stat().st_size, 0)
        self.assertEqual(json.loads((self.folder / "part-00000002/rows.ndjson").read_bytes())["avg_price"], "2.50")

    def test_repeated_cursor_and_changed_selection_stop(self):
        self.run_with(lambda *_: [footer("same")])
        with self.assertRaises(bulk.ExportError):
            self.run_with(lambda *_: [footer("same")])
        self.args.game = "pokemon"
        with self.assertRaises(bulk.ExportError):
            self.run_with(lambda *_: self.fail("wrong game hit the network"))
        self.assertEqual(len(list(self.folder.iterdir())), 1)

    def test_interrupted_network_rolls_back_only_the_current_page(self):
        def stream(*_):
            yield record(1)
            raise ConnectionResetError()
        with self.assertRaises(ConnectionResetError):
            self.run_with(stream)
        self.assertEqual(list(self.folder.iterdir()), [])

    @patch("bulk_export.HTTPSConnection")
    def test_redirects_are_never_followed(self, conn):
        client = conn.return_value
        client.getresponse.return_value.status = 302
        with self.assertRaises(bulk.ExportError):
            with redirect_stdout(StringIO()):
                bulk.run(self.args, "fake_value")
        client.request.assert_called_once()
        self.assertNotIn("fake_value", client.request.call_args.args[1])
        client.close.assert_called_once()
        self.assertEqual(list(self.folder.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
