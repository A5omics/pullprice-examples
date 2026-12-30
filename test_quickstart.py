import unittest
from datetime import date
from public_prices import HEADER, SETS
from quickstart import compare

DAY = date(2026, 12, 30)
A, B, C = "pokemon-prize-pack-series", "pokemon-scarlet-violet", "fab-part-the-mistveil"


def csv(edition, *lines):
    return HEADER + "\n" + "".join(
        f'{pid},1,{number},"{title}",Normal,2.34,{basis},{stamp},https://pull-price.com/cards/{SETS[edition]}/card-{pid}\n'
        for pid, number, title, basis, stamp in lines)


def gardevoir(edition):
    pid = 518689 if edition == A else 487951
    return csv(edition, (pid, "086/198", "Gardevoir ex - 086/198", "market", DAY))


class Quickstart(unittest.TestCase):
    def test_pair_is_ordered_and_each_set_read_once(self):
        calls = []
        r = compare("086/198", "Gardevoir", read=lambda e: calls.append(e) or gardevoir(e), today=DAY)
        self.assertEqual(calls, [A, B])
        self.assertEqual([p["marketUsdCents"] for p in r["products"]], [234, 234])
        self.assertEqual(r["comparisonPreview"], "https://api.pull-price.com/try?via=github&product=518689&compare=487951")

    def test_two_treatments_one_download_no_false_prices(self):
        calls = []
        text = csv(C, (551458, "MST001", "Nuu, Alluring Desire", "market", "2026-12-22"),
                   (543928, "MST001", "Nuu, Alluring Desire (Marvel)", "low_ask", DAY))
        r = compare("mst001", read=lambda e: calls.append(e) or text, today=DAY)
        self.assertEqual(calls, [C])
        self.assertEqual([p["status"] for p in r["products"]], ["not_market", "too_old"])
        self.assertEqual([p["marketUsdCents"] for p in r["products"]], [None, None])
        single = compare("MST001", "Marvel", read=lambda _: text, today=DAY)
        self.assertEqual(single["matches"], 1)
        self.assertNotIn("comparisonPreview", single)

    def test_no_guessing_or_requests_for_unknown_and_invalid_values(self):
        def offline(_):
            self.fail("Unexpected download")
        for num, title in [("86/198", None), ("086/198", "Cloud")]:
            self.assertEqual(compare(num, title, read=offline)["matches"], 0)
        for num, title in [("https://example.org", None), ("10", "ab")]:
            with self.assertRaises(ValueError):
                compare(num, title, read=offline)

    def test_changed_identity_or_second_feed_failure_stops_comparison(self):
        for bad in ["", gardevoir(B).replace("Gardevoir", "Another"), gardevoir(B).replace("487951", "123")]:
            with self.assertRaises(ValueError):
                compare("086/198", read=lambda e: gardevoir(A) if e == A else bad, today=DAY)
