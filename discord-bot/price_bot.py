"""One-server, private /price replies. No Discord connection unless --serve."""
import argparse
import asyncio
import datetime as dt
import logging
import math
import os
import re
import sys

import aiohttp
import discord
from discord import app_commands

URL = "https://api.pull-price.com/v1/quotes"
NO_MENTIONS = discord.AllowedMentions.none()
UNAVAILABLE = "Price lookup unavailable. Ask the bot owner to check configuration or retry later."


def clean(text):
    text = " ".join(str(text).split())[:140].replace("@", "＠")
    return discord.utils.escape_markdown(text, ignore_links=False)


def render(body, product, today):
    if (body["currency"], body["source"], body["marketOnly"], body["maxAgeDays"]) != (
            "USD", "tcgcsv_tcgplayer", True, 7):
        return UNAVAILABLE
    if body["missing"] == [product] and not body["data"]:
        return f"No card found for #{product}. Check the numeric TCGplayer product ID."
    row, = body["data"]
    if row["tcgplayerProductId"] != product or body["missing"]:
        return UNAVAILABLE
    name = clean(row["name"])
    if row["status"] != "quoted" or row["basis"] != "market" or not row["printing"]:
        return f"{name} · #{product} · No recent USD market quote. Check the printing or try later."
    day = dt.date.fromisoformat(row["asOf"])
    price = row["price"]
    if not (0 <= (today-day).days <= 7 and type(price) in (float, int)
            and math.isfinite(price) and price > 0):
        return UNAVAILABLE
    return (f"**{name}** · {clean(row['setCode'])} · {clean(row['printing'])} · #{product}\n"
            f"**${price:,.2f} USD** market · {day.isoformat()} UTC\n"
            "TCGplayer via TCGCSV · PullPrice")


async def quote(product, key):
    if not 1 <= product <= 999999999 or not key:
        return UNAVAILABLE
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=7)) as session:
            async with session.get(URL, headers={"Authorization": "Bearer " + key,
                                   "User-Agent": "PullPrice-Discord-Example/1.0"},
                                   params={"tcgplayer_ids": str(product), "market_only": "true",
                                           "max_age_days": "7"}, allow_redirects=False) as response:
                if response.status == 429:
                    return "Price request limit reached. Try again later."
                if response.status != 200:
                    return UNAVAILABLE
                return render(await response.json(), product, dt.datetime.now(dt.UTC).date())
    except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError, OverflowError):
        return UNAVAILABLE


class PriceBot(discord.Client):
    def __init__(self, guild_id, key):
        super().__init__(intents=discord.Intents.none(), allowed_mentions=NO_MENTIONS)
        self.server = discord.Object(id=guild_id)
        self.key = key
        self.tree = app_commands.CommandTree(self, fallback_to_global=False)

        @self.tree.command(name="price", guild=self.server,
                           description="Check a recent USD market price privately")
        @app_commands.guild_only()
        @app_commands.describe(product="Numeric TCGplayer product ID, for example 517045")
        @app_commands.checks.cooldown(6, 60, key=lambda i: i.guild_id)
        async def price(interaction: discord.Interaction,
                        product: app_commands.Range[int, 1, 999999999]):
            if interaction.guild_id != self.server.id:
                return
            await interaction.response.defer(ephemeral=True, thinking=True)
            answer = await quote(product, self.key)
            await interaction.edit_original_response(content=answer, allowed_mentions=NO_MENTIONS)

        @price.error
        async def failed(interaction, error):
            if isinstance(error, app_commands.CommandOnCooldown):
                await interaction.response.send_message("Please wait a minute before retrying.",
                                                        ephemeral=True, allowed_mentions=NO_MENTIONS)
            elif interaction.response.is_done():
                await interaction.edit_original_response(content=UNAVAILABLE, allowed_mentions=NO_MENTIONS)
            else:
                await interaction.response.send_message(UNAVAILABLE, ephemeral=True, allowed_mentions=NO_MENTIONS)

    async def setup_hook(self):
        # sync replaces the dedicated application's guild command set.
        commands = await self.tree.fetch_commands(guild=self.server)
        if any(c.name != "price" or c.type != discord.AppCommandType.chat_input for c in commands):
            raise RuntimeError("Expected a dedicated application")
        await self.tree.sync(guild=self.server)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sample", action="store_true")
    mode.add_argument("--check", type=int, metavar="PRODUCT_ID")
    mode.add_argument("--serve", action="store_true")
    args = parser.parse_args()
    if args.sample:
        body = dict(currency="USD", source="tcgcsv_tcgplayer", marketOnly=True, maxAgeDays=7,
                    data=[dict(name="Example Card", setCode="DEMO", printing="Foil", status="quoted",
                               tcgplayerProductId=123, asOf="2026-12-30", basis="market", price=4.25)], missing=[])
        print("Fictional example\n" + render(body, 123, dt.date(2026, 12, 31)))
        return 0
    key = os.getenv("PULLPRICE_KEY", "").strip()
    if not key:
        sys.exit("Set PULLPRICE_KEY in the private bot environment.")
    if args.check is not None:
        result = asyncio.run(quote(args.check, key))
        print(result)
        return 0 if " USD** market · " in result else 1
    guild = os.getenv("DISCORD_GUILD_ID", "")
    token = os.getenv("DISCORD_BOT_TOKEN", "").strip()
    if not token or not re.fullmatch(r"[1-9][0-9]{15,19}", guild):
        sys.exit("Set DISCORD_GUILD_ID and DISCORD_BOT_TOKEN for a dedicated private server app.")
    PriceBot(int(guild), key).run(token, log_handler=None)
    return 0


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    try:
        sys.exit(main())
    except Exception:
        sys.exit("Startup failed. Check the dedicated app, server ID, permissions and credentials privately.")
