import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
import datetime as dt
import discord
import price_bot as bot


def data(**fields):
    row = dict(name="Example", setCode="SET", printing="Cold Foil", status="quoted",
               tcgplayerProductId=517045, asOf="2026-12-30", basis="market", price=4.25)
    row.update(fields)
    return dict(currency="USD", source="tcgcsv_tcgplayer", marketOnly=True, maxAgeDays=7,
                data=[row], missing=[])


class BotTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bot = bot.PriceBot(42, "secret-placeholder")
        self.command, = self.bot.tree.get_commands(guild=self.bot.server)
        self.event = SimpleNamespace(guild_id=42, response=AsyncMock(), edit_original_response=AsyncMock())

    async def asyncTearDown(self):
        await self.bot.close()

    async def test_guild_scope(self):
        self.assertEqual(self.bot.tree.get_commands(), [])
        self.assertEqual(self.bot.intents.value, 0)
        spec = self.command.to_dict(self.bot.tree)
        self.assertEqual(spec["name"], "price")
        self.assertFalse(spec["dm_permission"])
        arg, = spec["options"]
        self.assertEqual((arg["name"], arg["min_value"], arg["max_value"]), ("product", 1, 999999999))
        self.event.guild_id = 43
        with patch.object(bot, "quote", new_callable=AsyncMock) as fetch:
            await self.command.callback(self.event, 517045)
            fetch.assert_not_awaited()

    async def test_existing_app(self):
        tree = self.bot.tree
        with patch.object(tree, "fetch_commands", return_value=[SimpleNamespace(name="different")]), \
             patch.object(tree, "sync") as sync:
            with self.assertRaises(RuntimeError):
                await self.bot.setup_hook()
            sync.assert_not_awaited()

    async def test_register(self):
        tree = self.bot.tree
        with patch.object(tree, "fetch_commands", return_value=[]), patch.object(tree, "sync") as sync:
            await self.bot.setup_hook()
            sync.assert_awaited_once_with(guild=self.bot.server)

    async def test_reply(self):
        async def fake(product, key):
            self.event.response.defer.assert_awaited_once_with(ephemeral=True, thinking=True)
            return bot.render(data(name="@everyone"), product, dt.date(2027, 1, 1))
        with patch.object(bot, "quote", fake):
            await self.command.callback(self.event, 517045)
        reply = self.event.edit_original_response.await_args.kwargs
        self.assertEqual(reply["allowed_mentions"].to_dict()["parse"], [])
        for marker in ("$4.25 USD", "2026-12-30 UTC", "Cold Foil", "TCGplayer via TCGCSV", "#517045"):
            self.assertIn(marker, reply["content"])
        for marker in ("@everyone", self.bot.key):
            self.assertNotIn(marker, reply["content"])

    async def test_reject_unfit_quotes(self):
        day = dt.date(2027, 1, 1)
        for fields in (dict(status="not_market"), dict(printing=None), dict(asOf="2027-01-02"),
                       dict(basis="low_ask"), dict(asOf="2026-12-24"), dict(price=None),
                       dict(price=float("nan")), dict(tcgplayerProductId=999), dict(price=True)):
            self.assertNotIn("$", bot.render(data(**fields), 517045, day))
        for fields in (dict(currency="EUR"), dict(source="unknown"), dict(marketOnly=False)):
            self.assertEqual(bot.render({**data(), **fields}, 517045, day), bot.UNAVAILABLE)
        self.assertIn("No card", bot.render({**data(), "missing":[517045], "data":[]}, 517045, day))

    async def test_transport(self):
        with patch("price_bot.aiohttp.ClientSession") as client:
            get = MagicMock()
            client.return_value.__aenter__.return_value.get = get
            response = get.return_value.__aenter__.return_value
            for code in (301, 401, 429, 500, 200):
                response.status = code
                response.json.side_effect = ValueError(self.bot.key)
                result = await bot.quote(517045, self.bot.key)
                self.assertNotIn(self.bot.key, result)
                self.assertIn("limit" if code == 429 else "unavailable", result)
            self.assertEqual(get.call_args.args, ("https://api.pull-price.com/v1/quotes",))
            self.assertFalse(get.call_args.kwargs["allow_redirects"])
            self.assertNotIn(self.bot.key, str(get.call_args.kwargs["params"]))
            get.side_effect = TimeoutError(self.bot.key)
            self.assertEqual(await bot.quote(517045, self.bot.key), bot.UNAVAILABLE)
