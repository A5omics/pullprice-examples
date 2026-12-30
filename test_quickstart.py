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
        for value in ["86/198", "Gardevoir ex #86/198", "Gardevoir ex #86"]:
            r = compare(value, read=offline) if "#" not in value else compare(name=value, read=offline)
            self.assertEqual(r["matches"], 0)
            self.assertEqual(r["products"], [])
            self.assertNotIn("comparisonPreview", r)
            self.assertEqual([x["tcgplayerProductId"] for x in r["numberSuggestions"]], [518689, 487951])
        for value in ["Cloud #86/198", "Gardevoir ex #86/0198", "Gardevoir ex #86/165"]:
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
        if sys.version_info >= (3, 10):
            self.assertEqual(r["history"]["signup"], "https://api.pull-price.com/signup?via=github")
            self.assertEqual(r["history"]["command"].split()[5:], list(map(str, ids)))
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
        self.assertEqual(history["signup"], result["comparisonPreview"] + "#selected-api")
        single = compare(products=[487951], read=gardevoir, today=DAY)
        self.assertEqual(single["history"]["signup"],
                         "https://api.pull-price.com/try?via=github&product=487951#selected-api")
        reverse = compare(products=[487951, 518689], read=gardevoir, today=DAY)
        self.assertEqual(reverse["history"]["signup"],
                         "https://api.pull-price.com/try?via=github&product=487951&compare=518689#selected-api")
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
            pair = compare(products=[487951, 518689], read=gardevoir, today=DAY)
        self.assertEqual(result["products"][0]["marketUsdCents"], 234)
        self.assertEqual(pair["history"]["signup"], pair["comparisonPreview"] + "#selected-api")
        self.assertNotIn("command", pair["history"])
        self.assertEqual(result["history"]["signup"], result["products"][0]["preview"] + "#selected-api")
        self.assertNotIn("command", result["history"])
        self.assertIn("Python 3.10", result["history"]["setup"])


class NamePages(unittest.TestCase):
    def offline(self, *_):
        self.fail("Discovery must not fetch prices")

    def test_complete_ordered_search(self):
        from quickstart import directory, identity
        expected = [identity(r) for r in directory() if "energy" in r[3].lower()]
        seen = []
        page = 1
        while page is not None:
            result = compare(name="Energy", page=page, read=self.offline)
            self.assertEqual(result["page"], page)
            self.assertEqual(result["matches"], len(expected))
            self.assertEqual(sum(result["setCounts"].values()), len(expected))
            self.assertLessEqual(len(result["candidates"]), 20)
            seen.extend(result["candidates"])
            self.assertEqual(result["nextPage"], page + 1 if len(seen) < len(expected) else None)
            page = result["nextPage"]
        self.assertEqual(seen, expected)
        self.assertEqual(len(seen), 117)
        self.assertEqual(len(result["candidates"]), 17)

    def test_set_filter_before_paging(self):
        first = compare(name="Token", edition="mtg-foundations", read=self.offline)
        last = compare(name="Token", edition="mtg-foundations", page=2, read=self.offline)
        self.assertEqual(first["setCounts"], {"mtg-final-fantasy": 53, "mtg-foundations": 26})
        self.assertEqual(first["matches"], 26)
        self.assertEqual(first["nextPage"], 2)
        self.assertIsNone(last["nextPage"])
        rows = first["candidates"] + last["candidates"]
        self.assertEqual(len({r["tcgplayerProductId"] for r in rows}), 26)
        self.assertTrue(all(r["edition"] == "mtg-foundations" for r in rows))

    def test_filtered_miss_and_exact_boundary(self):
        empty = compare(name="Energy", edition=C, read=self.offline)
        self.assertEqual(empty["matches"], 0)
        self.assertIn(A, empty["setCounts"])
        self.assertIsNone(empty["nextPage"])
        exact = compare(name="Strike", read=self.offline)
        self.assertEqual(len(exact["candidates"]), 20)
        self.assertFalse(exact["truncated"])
        self.assertIsNone(exact["nextPage"])

    def test_disallow_unsafe_combinations(self):
        for page in [0, -1, 7, True, 1.5, "2"]:
            with self.assertRaises(ValueError):
                compare(name="Energy", page=page, read=self.offline)
        for opts in [dict(name="Cloud #10"), dict(products=[630870]), dict(number="10", name="Cloud"),
                     dict(name="Cloud", edition="other")]:
            with self.assertRaises(ValueError):
                compare(page=1, read=self.offline, **opts)


class SetNumber(unittest.TestCase):
    def test_one_set_only_and_correct_history(self):
        for opts, edition, pid in [(dict(number="086/198"), A, 518689),
                                   (dict(name="Gardevoir ex #086/198"), B, 487951)]:
            calls = []
            result = compare(**opts, edition=edition, read=lambda e: calls.append(e) or gardevoir(e), today=DAY)
            self.assertEqual(calls, [edition])
            self.assertEqual(result["matches"], 1)
            self.assertEqual(result["products"][0]["tcgplayerProductId"], pid)
            self.assertEqual(result["history"], compare(products=[pid], read=gardevoir, today=DAY)["history"])

    def test_no_cross_set_fallback(self):
        def offline(*_):
            self.fail("Unexpected request")
        miss = compare("086/198", edition=C, read=offline)
        self.assertEqual(miss["matches"], 0)
        self.assertNotIn("history", miss)
        padded = compare("86/198", edition=A, read=offline)
        self.assertEqual([r["tcgplayerProductId"] for r in padded["numberSuggestions"]], [518689])
        self.assertNotIn("history", padded)
        for opts in [dict(products=[518689], edition=A), dict(number="086/198", edition="invalid"),
                     dict(name="Gardevoir #086/198", edition=A, page=1)]:
            with self.assertRaises(ValueError):
                compare(**opts, read=offline)

    def test_same_set_treatments_require_selection(self):
        data = csv(C, (551458, "MST001", "Nuu, Alluring Desire", "market", DAY),
                   (543928, "MST001", "Nuu, Alluring Desire (Marvel)", "market", DAY))
        result = compare("MST001", edition=C, read=lambda _: data, today=DAY)
        self.assertEqual(result["matches"], 2)
        self.assertNotIn("history", result)
        self.assertIn("--products", result["next"])


class OfflineNumberClues(unittest.TestCase):
    def test_short_numbers_are_only_suggestions(self):
        for query in ["Dodrio #85", "Dodrio 85", "Dodrio #085"]:
            result = compare(name=query, read=self.offline)
            self.assertEqual(result["matches"], 0)
            self.assertFalse(result.get("products"))
            self.assertEqual([r["tcgplayerProductId"] for r in result["numberSuggestions"]], [565454, 516654])
            self.assertNotIn("history", result)
        one = compare(name="Dodrio #85", edition="pokemon-151", read=self.offline)
        self.assertEqual([r["collectorNumber"] for r in one["numberSuggestions"]], ["085/165"])
        self.assertEqual(compare(name="Charizard #199", read=self.offline)["numberSuggestions"][0]["tcgplayerProductId"], 517045)

    def test_short_number_requires_name_and_respects_exact_spelling(self):
        for query in ["Dodrio #0085", "Dodrio #85/999", "Nuu #1", "Charizard #085"]:
            self.assertNotIn("numberSuggestions", compare(name=query, read=self.offline))
        self.assertNotIn("numberSuggestions", compare("85", edition="pokemon-151", read=self.offline))
        self.assertNotIn("numberSuggestions", compare(name="Dodrio #85", edition=B, read=self.offline))

    def offline(self, *_):
        self.fail("A number clue must never fetch a checklist")

    def test_literal_hit_and_other_set(self):
        query = "Dodrio 085/165"
        result = compare(name=query, read=self.offline)
        self.assertEqual(result["matches"], 1)
        self.assertEqual([c["tcgplayerProductId"] for c in result["candidates"]], [565454])
        self.assertEqual([c["tcgplayerProductId"] for c in result["numberSuggestions"]], [516654])
        self.assertIn("numberSuggestions", result["next"])
        prize = compare(name=query, edition=A, read=self.offline)
        self.assertNotIn("numberSuggestions", prize)
        base = compare(name=query, edition="pokemon-151", read=self.offline)
        self.assertEqual(base["matches"], 0)
        self.assertEqual(base["numberSuggestions"], result["numberSuggestions"])
        self.assertNotIn("numberSuggestions", compare(name=query, edition=B, read=self.offline))

    def test_missing_separator_and_padded_codes_stay_unpriced(self):
        for query, expected in [("Cloud 10", [630870]), ("Angelo 19 // 20", [637054]),
                                ("Traveling Chocobo 551a", [630946]), ("Rhinar WTR001 // WTR075", [225292]),
                                ("Nuu mst001", [543928, 551458]), ("Gardevoir ex 86/198", [518689, 487951])]:
            with self.subTest(query=query):
                result = compare(name=query, read=self.offline)
                self.assertEqual(result["matches"], 0)
                self.assertEqual([c["tcgplayerProductId"] for c in result["numberSuggestions"]], expected)
                self.assertFalse({"products", "history", "comparisonPreview"} & result.keys())
                for c in result["numberSuggestions"]:
                    self.assertEqual(set(c), {"edition", "tcgplayerProductId", "collectorNumber", "name"})

    def test_no_short_or_conflicting_clues(self):
        for query in ["Cloud 010", "Nuu MST002999", "Cloud MST001", "Nuu 1/2/3", "Cl 10",
                      "Cloud 10 extra", "Gardevoir ex 86/0198", "Gardevoir ex 086/198"]:
            self.assertNotIn("numberSuggestions", compare(name=query, read=self.offline))

    def test_mutating_a_result_does_not_change_subsequent_searches(self):
        from quickstart import directory
        data = directory()
        original = data[0][3]
        data[0][3] = "edited"
        self.assertEqual(directory()[0][3], original)
        result = compare(name="Nuu MST001", read=self.offline)
        result["numberSuggestions"][0]["name"] = "edited"
        again = compare(name="Nuu MST001", read=self.offline)
        self.assertNotEqual(again["numberSuggestions"][0]["name"], "edited")

    def test_price_requests_remain_live_and_skip_normalizing_names(self):
        from unittest.mock import patch
        calls = []
        with patch("quickstart._catalog", side_effect=AssertionError("Unexpected name index")):
            for value in ["2.34", "3.21"]:
                def reader(edition):
                    calls.append(edition)
                    return gardevoir(edition).replace("2.34", value)
                data = compare(products=[518689], read=reader, today=DAY)
                self.assertEqual(data["products"][0]["marketUsdCents"], int(value.replace(".", "")))
        self.assertEqual(calls, [A, A])
