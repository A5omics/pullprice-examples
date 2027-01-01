# Why PullPrice and TCGCSV can show different card prices

A card’s latest market price and its lowest asking price answer different questions. The date matters too. A file update and a daily observation can land hours apart, even on the same UTC day.

On January 1, 2027 we checked **11 exact printings**. All 11 PullPrice market prices equaled the values in the latest [TCGCSV](https://tcgcsv.com/) files we fetched. The files were last modified December 31 UTC, while the [PullPrice checklists](https://api.pull-price.com/coverage#price-types) showed January 1. **Zero market pairs qualified for a same-date claim.**

For a date-aligned comparison we also checked low asks on December 31. Four printings had a fresh observation that day. Two matched the file and two differed. Seven had no fresh point to compare.

| Product | Printing | December 31 low ask |
| --- | --- | --- |
| 225153 | Unlimited Edition Normal | Different |
| 225211 | Unlimited Edition Rainbow Foil | Equal |
| 502552 | Normal | Different |
| 516997 | Holofoil | Equal |

[All 11 outcomes and dates](feed-check-2027-01-01.json) · [Code](compare_feed.py) · [History fields](https://api.pull-price.com/docs#batch-history)

## Repeat the comparison

From the repository root, use Python 3.10 or newer. The first two commands run offline. The third downloads three public checklists and three price feeds without a key.

```sh
python3 -B -m unittest test_compare_feed test_public_prices test_market_coverage test_quotes
python3 -B market_coverage.py --sample
python3 -B compare_feed.py
```

To compare historical lows too, set `PULLPRICE_KEY` in your server environment with a [free key](https://api.pull-price.com/signup?via=github). Run `python3 -B compare_feed.py --history`. This adds six history requests before retries. The credential goes only to api.pull-price.com. Live prices and file dates change. The saved report records the original outcomes without distributing a copy of either feed.

## What qualifies

1. We took every product in the [fixed identity file](identity-2027-01-01.json) from three public checklists. Welcome to Rathe supplies seven, Pokémon 151 two and Magic Foundations two. Match the numeric TCGplayer product and exact printing. Skip missing or ambiguous matches.
2. For `priceCheck`, compare a USD market quote dated today with TCGCSV’s marketPrice from a file last modified today or yesterday UTC. Require exact equality in cents. For `sameDateCheck`, also require the file’s HTTP Last-Modified date to equal the checklist’s as_of day.
3. For `sameDateLowCheck`, compare TCGCSV lowPrice with the PullPrice daily history min on the file’s modification date. Require one observed point for that printing. Exclude carried values, missing lows and other dates. The history avg field can mix price types, so this check never uses it.

PullPrice ingests TCGCSV data from TCGplayer. These comparisons test how a shared source appears at two stages. They cannot establish an independent valuation, the time of a sale, or which price was available at a particular hour. A difference warrants checking refresh times before changing inventory.
