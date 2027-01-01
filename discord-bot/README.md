# Private Discord card price bot in Python

Run `/price product:517045` for the headline printing of Charizard ex. Only the person who asked sees the response. In the default mode, each accepted lookup calls [PullPrice quotes](https://api.pull-price.com/docs#quotes) once and returns a USD market price at most seven UTC days old. Listings, graded prices and archive references are excluded.

For daily Riftbound prices, [compare 14 Radiance pairs in one batch](#daily-riftbound-prices-for-a-discord-bot).

A January 1, 2027 [PullPrice](https://api.pull-price.com/try?product=517045) check returned this example. Prices change.

> **Charizard ex - 199/165** · mew-23237 · Holofoil · #517045<br>
> **$302.36 USD** market · 2027-01-01 UTC<br>
> TCGplayer via TCGCSV · PullPrice

## Try the command without Discord

Use Python 3.13 on macOS or Linux. From a fresh terminal run

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples/discord-bot
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python price_bot.py --sample
python -m unittest -v
```

The fictional Foil sample and tests run offline after installation. The tests simulate Discord interactions and network failures.

## Get a real quote

[Get a free PullPrice key](https://api.pull-price.com/signup?via=gh-discord). Store it as `PULLPRICE_KEY` in the bot host’s secret manager. For a local check in Bash, use a hidden prompt so the key stays out of shell history.

```bash
read -rs -p 'PullPrice key ' PULLPRICE_KEY
echo
export PULLPRICE_KEY
python price_bot.py --check 517045
```

Try [finding a different product ID](https://api.pull-price.com/find). For example, Nuu in Part the Mistveil has a Normal printing at 551458 and a Marvel Cold Foil at 543928. A product can have several finishes. Check the returned printing before using the price. A missing, stale or unsupported market price gives a message instead of a zero. Check mode exits with code 1 when no usable price is available.

## Daily Riftbound prices for a Discord bot

Use the optional Radiance mode to compare the Signature and Overnumbered copies of one card. The first supported lookup of each UTC day fetches all [28 reviewed product IDs](../riftbound-radiance.md) in one request. Further lookups use the in-memory snapshot. The bot responds privately when asked. It never schedules channel posts.

**Try Yone first.** [Open both price histories without a key](https://api.pull-price.com/try?via=gh-discord&product=724662&compare=721354) and select **Show prices**. The star in `181*/167` identifies the Signature copy. The other card reads `181/167`. Both are foil.

After the installation and key setup above, run this check in your terminal. It needs no Discord credentials.

```sh
python price_bot.py --check 724662 --daily-riftbound
```

A January 1, 2027 check returned these TCGplayer USD market quotes via TCGCSV. The date is the market observation, which can precede the lookup.

| Yone, Blademaster | Product ID | Market | As of UTC |
| --- | --- | --- | --- |
| Heartsteel Signature | 724662 | $353.41 | 2026-12-31 |
| Heartsteel Overnumbered | 721354 | $37.48 | 2026-12-31 |

To use this mode, follow the private server setup below and replace the startup command in step 4 with `python price_bot.py --serve --daily-riftbound`. In step 5 use `/price product:724662` or `/price product:721354`. Both return the same pair, Signature first. Unsupported IDs use no API calls. Omit the flag to return to individual lookups across games.

One running process with requests every day of a 31-day month uses 31 successful batch requests. Idle days use zero. Restarts, separate processes, CLI checks and retries can add requests. After a failed fetch, the next lookup can retry after one minute. The bot does not fall back to yesterday’s snapshot. A missing quote, mismatched printing or price older than seven UTC days stays unavailable. New observations after a successful fetch appear on the next daily refresh.

## Connect your private server

1. Create a **dedicated** bot application in the [Discord developer portal](https://discord.com/developers/applications). Use a server you manage. Leave privileged intents and the interactions endpoint URL off. This example receives interactions over the gateway and reads no message content.
2. Use the app’s Guild Install link with `bot` and `applications.commands` scopes. No administrator permission is needed. Limit access through Server Settings → Integrations. Everyone allowed to invoke the command shares the bot owner’s API quota.
3. Enable Discord Developer Mode and copy the server ID. Set `DISCORD_GUILD_ID` to that number. Set `DISCORD_BOT_TOKEN` privately alongside `PULLPRICE_KEY`. Never paste credentials in Discord, source files or command arguments. Rotate exposed credentials immediately.
4. Run `python price_bot.py --serve` on the host. Startup syncs this application’s guild commands. It replaces an existing slash command named price and stops if it finds other commands in that guild. Do not reuse an application. Keep the process running.
5. Choose `/price` and enter `517045` in the product field. Confirm the reply is private, has the expected printing and shows a recent UTC date. Stop with Ctrl+C. Remove the app in Integrations when retiring it, then revoke its keys.

The bot limits the whole server to six commands per minute per running process. Restarting clears that cooldown. Your plan’s monthly quota still applies. At 100 lookups per day, a 31-day month uses 3,100 requests before other traffic. [Compare plan limits](https://api.pull-price.com/pricing).

The example disables process logging and uses generic errors. If registration fails, check the server ID and app installation. If a lookup fails, run the private check above and inspect [usage](https://api.pull-price.com/dashboard). Never publish request headers, full exception traces or environment dumps.

[Discord command registration](https://docs.discord.com/developers/interactions/application-commands) · [discord.py interactions](https://discordpy.readthedocs.io/en/stable/interactions/api.html)
