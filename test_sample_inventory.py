from datetime import date
from io import StringIO
import unittest

from public_prices import HEADER, SETS
from sample_inventory import ImportFailure, preview

DAY = date(2026, 12, 30)
EDITION = "fab-part-the-mistveil"
SRC = "tcgplayer_id,quantity,printing\n"


def feed(basis="market", stamp=DAY):
    link = "https://pull-price.com/cards/" + SETS[EDITION] + "/nuu-"
    return (HEADER + "\n" +
            f'551458,1,MST001,"Nuu, Alluring Desire",Normal,2.34,{basis},{stamp},{link}normal\n'
            f'543928,1,MST001,"Nuu, Alluring Desire (Marvel)",Cold Foil,40.01,market,{DAY},{link}marvel\n')


class SampleInventory(unittest.TestCase):
    def test_same_set_one_read_and_finish_totals(self):
        calls = []
        source = SRC + "551458,2,Normal\n543928,1,Cold  Foil\n551458,1,NORMAL\n"
        result = preview(StringIO(source), read=lambda e: calls.append(e) or feed(), today=DAY)
        self.assertEqual(calls, [EDITION])
        self.assertEqual(result["pricedCopies"], 4)
        self.assertEqual(result["totalUsdCents"], 4703)
        self.assertEqual([r["lineUsdCents"] for r in result["rows"]], [702, 4001])

    def test_partial_subtotal_never_becomes_total(self):
        source = SRC + "551458,1,\n109258,4,\n551458,2,Cold Foil\n"
        result = preview(StringIO(source), read=lambda e: feed(), today=DAY)
        self.assertIsNone(result["totalUsdCents"])
        self.assertEqual(result["subtotalUsdCents"], 234)
        self.assertEqual(result["unpricedCopies"], 6)
        self.assertEqual([r["status"] for r in result["rows"]], ["quoted","outside_sample","printing_mismatch"])
        for row in result["rows"][1:]:
            self.assertIsNone(row["marketUsdCents"])
            self.assertIsNone(row["lineUsdCents"])

    def test_stale_or_asking_price_never_valued(self):
        for raw, status in [(feed("low_ask"), "not_market"), (feed(stamp="2026-12-22"), "too_old")]:
            result = preview(StringIO(SRC + "551458,2,Normal\n"), read=lambda e: raw, today=DAY)
            self.assertEqual(result["rows"][0]["status"], status)
            self.assertIsNone(result["subtotalUsdCents"])
            self.assertIsNone(result["totalUsdCents"])

    def test_outside_and_invalid_files_do_not_send_ids(self):
        result = preview(StringIO(SRC + "109258,2,\n"), read=self.fail, today=DAY)
        self.assertEqual(result["unpricedCopies"], 2)
        self.assertIsNone(result["checkedUTC"])
        for body in ["551458,0,\n", "551458,1,,oops\n", "".join(f"{i},1,\n" for i in range(1,12))]:
            with self.assertRaises(ImportFailure):
                preview(StringIO(SRC + body), read=self.fail, today=DAY)

    def test_changed_product_stops_report(self):
        with self.assertRaises(ValueError):
            preview(StringIO(SRC + "551458,2,Normal\n"),
                    read=lambda e: feed().replace("Nuu", "Other"), today=DAY)
