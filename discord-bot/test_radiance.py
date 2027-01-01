import asyncio
import datetime as dt
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

import price_bot
import radiance as rad


TODAY = dt.date(2027, 1, 1)
A, B = 724662, 721354


def snapshot():
    rows = [
        dict(tcgplayerProductId=pid, name=f"Yone, Blademaster (Heartsteel {variant})",
             game="riftbound-league-of-legends-trad", setCode="rad-24819", printing="Foil",
             collectorNumber=number, status="quoted", basis="market", asOf="2026-12-31", price=price)
        for pid, variant, number, price in [(B, "Overnumbered", "181/167", 4.25),
                                            (A, "Signature", "181*/167", 12.50)]
    ]
    return dict(currency="USD", source="tcgcsv_tcgplayer", marketOnly=True, maxAgeDays=7,
                data=rows, missing=sorted(set(rad.BY_ID) - {A, B}))


class DailyTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.fetch = AsyncMock(return_value=snapshot())
        self.daily = rad.DailyRadiance(self.fetch, price_bot.render)
        self.day = self.enterContext(patch.object(rad, "utc_day", return_value=TODAY))

    async def test_one_request_for_concurrent_lookups_and_reversed_ids(self):
        self.assertEqual(len(set(rad.PRODUCTS.split(","))), 28)
        async def fetch(*args):
            await asyncio.sleep(0)
            return snapshot()
        self.fetch.side_effect = fetch
        answers = await asyncio.gather(*(self.daily.lookup(pid, "key") for pid in (A, B, A, B)))
        self.fetch.assert_awaited_once_with(rad.PRODUCTS, "key")
        self.assertEqual(len(set(answers)), 1)
        text = answers[0]
        self.assertIn(r"181\*/167", text)
        self.assertIn("181/167", text)
        self.assertLess(text.index("$12.50"), text.index("$4.25"))
        self.assertEqual(text.count("2026-12-31 UTC"), 2)
        self.assertNotIn("$", await self.daily.lookup(724638, "key"))

    async def test_rollover_and_failure_cooldown(self):
        self.assertIn("$", await self.daily.lookup(A, "key"))
        self.day.return_value += dt.timedelta(days=1)
        self.fetch.return_value = price_bot.LIMIT
        for _ in range(3):
            self.assertEqual(await self.daily.lookup(A, "key"), rad.RETRY)
        self.assertEqual(self.fetch.await_count, 2)
        self.daily.retry_after = 0
        self.fetch.return_value = snapshot()
        self.assertIn("$", await self.daily.lookup(B, "key"))
        self.assertEqual(self.fetch.await_count, 3)

    async def test_reject_incomplete_or_ambiguous_batch(self):
        for mutation in ({"marketOnly": 1}, {"currency": "EUR"}, {"missing": []},
                         {"missing": [B]+snapshot()["missing"]}, {"source": "unknown"}):
            with self.assertRaises(ValueError):
                rad.split_snapshot({**snapshot(), **mutation})

    async def test_isolate_bad_printing_without_suppressing_other_quote(self):
        for change in (dict(collectorNumber="181*/167"), dict(name="Another card"),
                       dict(setCode="other"), dict(printing="Normal"), dict(game="other"),
                       dict(status="too_old"), dict(asOf="2025-12-01"), dict(asOf="2027-01-02"),
                       dict(price=0), dict(price=None), dict(basis="low_ask")):
            body = snapshot()
            body["data"][0].update(change)
            daily = rad.DailyRadiance(AsyncMock(return_value=body), price_bot.render)
            result = await daily.lookup(B, "key")
            self.assertIn("$12.50", result)
            self.assertNotIn("$4.25", result)
            self.assertIn("#721354 · No verified quote", result)

    async def test_out_of_scope_id_makes_no_call(self):
        self.assertNotIn("$", await self.daily.lookup(517045, "key"))
        self.fetch.assert_not_awaited()

    async def test_private_interaction(self):
        with patch.object(price_bot, "fetch_quotes", self.fetch):
            client = price_bot.PriceBot(42, "key", True)
            try:
                cmd, = client.tree.get_commands(guild=client.server)
                self.assertIn("Riftbound", cmd.description)
                event = SimpleNamespace(guild_id=42, response=AsyncMock(), edit_original_response=AsyncMock())
                await cmd.callback(event, A)
                event.response.defer.assert_awaited_once_with(ephemeral=True, thinking=True)
                reply = event.edit_original_response.await_args.kwargs
                self.assertIn("$12.50", reply["content"])
                self.assertEqual(reply["allowed_mentions"].to_dict()["parse"], [])
            finally:
                await client.close()
