import csv
from datetime import date, timedelta
from io import StringIO
import unittest

from compare_inventory import compare, INVENTORY

START = date(2026, 6, 1)
END = START + timedelta(days=1)


def card(**changes):
    return dict(dict(tcgplayer_id="123", name="Example", quantity="2", printing="Normal",
                     game="magic", set_code="ab", collector_number="01", basis="market",
                     price_usd="0.29", line_usd="0.58", status="quoted", as_of=str(START)), **changes)


def export(rows):
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=INVENTORY)
    writer.writeheader()
    writer.writerows(rows)
    buffer.seek(0)
    return buffer


def run(a, b):
    return compare(export(a), export(b), START, END)


class CompareTest(unittest.TestCase):
    def test_added_quantity_does_not_inflate_price_move(self):
        new = card(quantity="3", price_usd="0.31", line_usd="0.93", as_of=str(END))
        report = run([card()], [new])
        self.assertEqual(report["summary"]["price_change_cents"], 4)
        self.assertEqual(report["summary"]["other_subtotal_changes_cents"], {"quantity_changed": 31})
        self.assertEqual(report["rows"][0]["comparable_copies"], 2)

    def test_disappearing_quote_is_not_a_loss(self):
        old = str(START - timedelta(days=7))
        lost = card(status="too_old", price_usd="", line_usd="", as_of=old)
        summary = run([card(as_of=old)], [lost])["summary"]
        self.assertIsNone(summary["price_change_cents"])
        self.assertIsNone(summary["after_subtotal_cents"])
        self.assertEqual(summary["other_subtotal_changes_cents"], {"quote_lost": -58})

    def test_references_and_new_quotes(self):
        ref = card(status="regional_only", basis="", trend_eur="0.88", price_usd="", line_usd="")
        self.assertEqual(run([ref], [ref])["rows"][0]["reason"], "unquoted")
        result = run([ref], [card()])["summary"]
        self.assertEqual(result["other_subtotal_changes_cents"], {"newly_quoted": 58})
        self.assertIsNone(result["price_change_cents"])

    def test_id_change_and_unchanged_market(self):
        a = card(tcgplayer_id="1")
        b = card(tcgplayer_id="2")
        s = run([a, card()], [card(), b])["summary"]
        self.assertEqual(s["other_subtotal_changes_cents"], {"removed": -58, "added": 58})
        self.assertEqual(s["price_change_cents"], 0)

    def test_identity_and_regression(self):
        for change in (dict(printing="Foil"), dict(game="other"), dict(collector_number="1"),
                       dict(set_code="other"), dict(name="Other")):
            self.assertEqual(run([card()], [card(**change)])["rows"][0]["reason"], "identity_changed")
        row = run([card()], [card(as_of="2026-05-31")])["rows"][0]
        self.assertEqual(row["reason"], "date_regressed")
        self.assertIsNone(row["price_change_cents"])

    def test_stop_before_reporting_partial_results(self):
        for rows in ([], [card(), card()], [card(line_usd="0.59")], [card(basis="low_ask")],
                     [card(price_usd="NaN")], [card(as_of="2026-05-25")], [card(as_of="2026-06-03")],
                     [card(status="too_old")], [card(requested_printing="Foil")], [card(quantity="0")]):
            with self.assertRaises(ValueError):
                run([card()], rows)
        with self.assertRaises(ValueError):
            compare(export([card()]), export([card()]), END, START)
        with self.assertRaises(ValueError):
            compare(StringIO("unknown\n"), export([card()]), START, END)
