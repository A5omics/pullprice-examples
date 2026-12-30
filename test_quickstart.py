import unittest
import sys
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

    def test_discover_then_choose_across_sets(self):
        def offline(_):
            self.fail("Name-only discovery must stay local")
        r = compare(name="Gardevoir ex", read=offline)
        self.assertEqual(r["matches"], 5)
        self.assertFalse(r["truncated"])
        self.assertNotIn("products", r)
        self.assertTrue(all("marketUsdCents" not in c for c in r["candidates"]))
        self.assertEqual(compare(name="Cloud, Midgar", read=offline)["candidates"][0]["tcgplayerProductId"], 630870)
        self.assertEqual(compare(name="Nonexistent name", read=offline)["candidates"], [])
        broad = compare(name="the", read=offline)
        self.assertTrue(broad["truncated"])
        self.assertEqual(len(broad["candidates"]), 20)

    def test_padding_preserves_denominator_and_title_without_fetching(self):
        def offline(_):
            self.fail("No exact match")
        for value in ["86/198", "Gardevoir ex #86/198"]:
            r = compare(value, read=offline) if "#" not in value else compare(name=value, read=offline)
            self.assertEqual(r["matches"], 0)
            self.assertEqual(r["products"], [])
            self.assertNotIn("comparisonPreview", r)
            self.assertEqual([x["tcgplayerProductId"] for x in r["numberSuggestions"]], [518689, 487951])
        for value in ["Cloud #86/198", "Gardevoir ex #86/0198", "Gardevoir ex #86"]:
            self.assertNotIn("numberSuggestions", compare(name=value, read=offline))
        self.assertEqual(compare(name="Gardevoir ex #086/198", read=gardevoir, today=DAY),
                         compare("086/198", read=gardevoir, today=DAY))

    def test_cross_set_groups_and_original_order(self):
        calls = []
        text = csv(C, (551458, "MST001", "Nuu, Alluring Desire", "market", DAY),
                   (543928, "MST001", "Nuu, Alluring Desire (Marvel)", "low_ask", DAY))
        def read(e):
            calls.append(e)
            return text if e == C else gardevoir(e)
        ids = [551458, 487951, 543928, 518689]
        r = compare(products=ids, read=read, today=DAY)
        self.assertEqual(calls, [C, B, A])
        self.assertEqual([p["tcgplayerProductId"] for p in r["products"]], ids)
        self.assertIsNone(r["products"][2]["marketUsdCents"])
        self.assertNotIn("comparisonPreview", r)
        pair = compare(products=[487951, 518689], read=read, today=DAY)
        self.assertTrue(pair["comparisonPreview"].endswith("product=487951&compare=518689"))

    def test_invalid_id_or_conflicting_inputs_fail_before_download(self):
        def offline(_):
            self.fail("Unexpected download")
        for ids in [[], [True], ["518689"], [518689, 518689], [518689, 999999999], list(range(1, 12))]:
            with self.assertRaises(ValueError):
                compare(products=ids, read=offline)
        for options in [{}, dict(name="Cloud #"), dict(name="Cloud #10 #10"),
                        dict(number="10", name="Cloud #10"), dict(name="Cloud", products=[630870])]:
            with self.assertRaises(ValueError):
                compare(read=offline, **options)

    def test_id_lookup_checks_collector_number_too(self):
        with self.assertRaises(ValueError):
            compare(products=[518689, 487951], today=DAY,
                    read=lambda e: gardevoir(e) if e == A else gardevoir(e).replace(",086/198,", ",086/999,"))

    @unittest.skipIf(sys.version_info < (3, 10), "The history client requires Python 3.10+")
    def test_history_handoff_only_for_verified_explicit_ids(self):
        from unittest.mock import patch
        from pullprice import get_history
        from test_history import batch
        self.assertNotIn("history", compare("086/198", read=gardevoir, today=DAY))
        result = compare(products=[518689, 487951], read=gardevoir, today=DAY)
        history = result["history"]
        self.assertEqual(history["signup"], "https://api.pull-price.com/signup?via=github")
        command = history["command"].split()
        self.assertEqual(command[:5], ["python3", "pullprice.py", "--history", "30", "--observed-only"])
        self.assertEqual(command[5:], ["518689", "487951"])
        fixture = batch(487951, 518689)
        for row in fixture["data"]:
            row["history"] = [day for day in row["history"] if day["observed"]]
        with patch("pullprice._request", return_value=fixture) as read:
            get_history(command[5:], days=int(command[3]), observed_only=True, key="fixture")
            read.assert_called_once_with(
                "/v1/history?tcgplayer_ids=518689,487951&days=30&observed_only=true", "fixture")

    def test_overlap_is_bounded_and_does_not_reorder_ids(self):
        from threading import Barrier, Event, Lock
        from unittest.mock import patch
        import quickstart
        # A cannot finish until B and C have both been scheduled.
        first = Barrier(2, timeout=4)
        third = Event()
        lock = Lock()
        active = peak = 0
        calls = []

        def read(edition):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
                calls.append(edition)
            try:
                if edition in (A, B):
                    first.wait()
                    if edition == A:
                        self.assertTrue(third.wait(4))
                    return gardevoir(edition)
                third.set()
                return csv(C, (551458, "MST001", "Nuu, Alluring Desire", "market", DAY))
            finally:
                with lock:
                    active -= 1

        ids = [518689, 487951, 551458]
        with patch.object(quickstart, "download", read):
            result = compare(products=ids, read=read, today=DAY)
        self.assertEqual(peak, 2)
        self.assertCountEqual(calls, [A, B, C])
        self.assertEqual([p["tcgplayerProductId"] for p in result["products"]], ids)

    def test_failure_does_not_launch_queued_sets(self):
        from unittest.mock import patch
        import quickstart
        calls = []

        def read(edition):
            calls.append(edition)
            raise OSError("Unavailable checklist")

        with patch.object(quickstart, "download", read), self.assertRaises(OSError):
            compare(products=[518689, 487951, 551458], read=read, today=DAY)
        self.assertNotIn(C, calls)

    def test_download_crossing_utc_midnight_cannot_return_yesterdays_quote(self):
        from unittest.mock import patch
        with patch("quickstart.datetime") as clock, patch("public_prices.datetime") as start:
            start.now.return_value.date.return_value = DAY
            clock.now.return_value.date.return_value = date(2026, 12, 31)
            with self.assertRaisesRegex(ValueError, "UTC date changed"):
                compare(products=[518689], read=gardevoir)

    def test_older_python_keeps_prices_and_explains_history_requirement(self):
        from unittest.mock import patch
        with patch("quickstart.sys.version_info", (3, 9, 6)):
            result = compare(products=[518689], read=gardevoir, today=DAY)
        self.assertEqual(result["products"][0]["marketUsdCents"], 234)
        self.assertNotIn("command", result["history"])
        self.assertIn("Python 3.10", result["history"]["setup"])
