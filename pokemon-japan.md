# Pokémon price API example for Japanese promos and VSTAR Universe

Which price belongs in your collection when a search returns two records for Hoopa 155/XY-P? On December 29, 2026, one record had a current market quote and the other had last updated in November. Copying the newer price across both would hide the stale record.

Use the links below to compare your card with the artwork, set, number and finish on each record. The two IDs are candidates for inspection. Keep your existing ID unless you confirm a different catalog entry. Leave an unresolved price blank.

## Find Japanese Pokémon cards without a collector number

Two Japanese cards named Dunsparce have different TCGplayer IDs. The [DP2 deck card](https://pull-price.com/cards/pokemon-japan/dp2-25007/dunsparce) is **609124**. The [promotional card](https://pull-price.com/cards/pokemon-japan/pokemon-card-information-promoti-24198/dunsparce) is **617272**. On December 30, 2026, only the promo had a market quote. Using the name as a database key would assign a price to the wrong card.

[Compare both price histories without a key](https://api.pull-price.com/try?via=github&product=609124&compare=617272). Check both IDs and submit the form. A card can have no observed prices.

### Search offline with Python

[Download the December 30 directory](japanese-singles-2026-12-30.csv) and [the Python script](japanese_singles.py) into the same folder, or use the repository root. This sample covers 367 Japanese singles from 24 sets whose TCGplayer feed records lacked a collector number. Some physical cards still have a printed number. Compare the artwork and set before choosing a product ID. It contains product IDs, names, set codes and source links. Prices change, so the file leaves them out.

Run with Python 3.10 or newer. No packages, API key or network connection are needed for the search.

```sh
python3 japanese_singles.py Dunsparce --exact
python3 japanese_singles.py Dunsparce --set dp2-25007
python3 japanese_singles.py Pikachu --exact
```

The first search returns two candidates. The set filter narrows the second to one. The third returns three. An agent can read the JSON, show each candidate’s set and source URL, and ask which card matches. Only a two-result search returns `comparisonPreview`. A miss covers this sample alone. [Search the full catalog](https://api.pull-price.com/find) for other sets.

### Check a market price, an asking price and a missing quote

From the repository root, set `PULLPRICE_KEY` in your environment using a [free key](https://api.pull-price.com/signup?via=github). Each command requests three IDs together.

```sh
python3 pullprice.py 609101 609098 609124
python3 pullprice.py 609101 609098 609124 --include-asks
```

| DP2 product | Default result on December 30, 2026 | With asking prices included |
| --- | --- | --- |
| [Shieldon 609101](https://pull-price.com/cards/pokemon-japan/dp2-25007/shieldon) | USD 2.00 market, Unlimited | USD 2.00 market, Unlimited |
| [Armor Fossil 609098](https://pull-price.com/cards/pokemon-japan/dp2-25007/armor-fossil) | `not_market` | USD 3.95 low listing, Unlimited |
| Dunsparce 609124 | `no_quote` | `no_quote` |

Shieldon also has a 1st Edition printing. Check the returned printing before valuing your copy. Keep the listing separate from market prices and leave missing quotes blank.

## Run a comparison

From the repository root, use Node.js 22.12 or newer and a [free API key](https://api.pull-price.com/signup?via=github). Set PULLPRICE_KEY in your local environment. Keep credentials out of command arguments and chat. The [Node script](skills/pullprice/scripts/pullprice.mjs) needs no installed packages.

Each command pairs a TCGplayer product ID with its PullPrice card UUID. The first checks both market quotes in one request using a seven-day freshness limit. The second gets two 30-day summaries in one request. Both fit the Free plan.

## Hoopa 155/XY-P

Both names, numbers and finishes match. Check the set code and product ID to keep the two histories separate.

| Catalog record | Finish | Market status | Quote date | Observed days in 30 |
| --- | --- | --- | --- | ---: |
| [pr-1451 · 489917](https://pull-price.com/cards/pokemon/pr-1451/hoopa-155-xy-p-155-xy-p) | Holofoil | too_old · blank | 2026-11-25 | 0 |
| [xy-p-23908 · 602060](https://pull-price.com/cards/pokemon-japan/xy-p-23908/hoopa-155-xy-p-155-xy-p) | Holofoil | USD 202.77 | 2026-12-29 | 8 |

```sh
node skills/pullprice/scripts/pullprice.mjs watch 489917:295567a2-5928-46ee-ac72-08828431a13d 602060:d5046520-94c5-4fa5-9c5f-0b0eed9e7480
node skills/pullprice/scripts/pullprice.mjs watch 489917:295567a2-5928-46ee-ac72-08828431a13d 602060:d5046520-94c5-4fa5-9c5f-0b0eed9e7480 --days 30
```

## Mega Tokyo’s Pikachu 98/XY-P and 098/XY-P

Keep the leading zero when searching by number. Confirm the game and the selected product before switching records.

| Catalog record | Finish | Market status | Quote date | Observed days in 30 |
| --- | --- | --- | --- | ---: |
| [pr-1451 · 268261](https://pull-price.com/cards/pokemon/pr-1451/mega-tokyo-s-pikachu-98-xy-p-98-xy-p) | Normal | too_old · blank | 2026-10-27 | 0 |
| [xy-p-23908 · 602003](https://pull-price.com/cards/pokemon-japan/xy-p-23908/mega-tokyo-s-pikachu-098-xy-p-098-xy-p) | Normal | USD 299.99 | 2026-12-29 | 1 |

```sh
node skills/pullprice/scripts/pullprice.mjs watch 268261:97bb6839-2388-4910-bc68-3b201c4107b7 602003:6efa7f3b-b33e-44d3-89c5-264ded260549
node skills/pullprice/scripts/pullprice.mjs watch 268261:97bb6839-2388-4910-bc68-3b201c4107b7 602003:6efa7f3b-b33e-44d3-89c5-264ded260549 --days 30
```

## Latias 195/172 from VSTAR Universe

The Japanese catalog also contains a Jumbo version. Match the card size before using a quote.

| Catalog record | Finish | Market status | Quote date | Observed days in 30 |
| --- | --- | --- | --- | ---: |
| [pr-1528 · 479881](https://pull-price.com/cards/pokemon/pr-1528/latias-vstar-universe-japanese-exclusive-195-172) | Holofoil | too_old · blank | 2026-11-25 | 0 |
| [s12a-23645 · 571733](https://pull-price.com/cards/pokemon-japan/s12a-23645/latias-195-172-195-172) | Holofoil | USD 8.46 | 2026-12-29 | 23 |

```sh
node skills/pullprice/scripts/pullprice.mjs watch 479881:18d92035-36e3-489c-8f8c-b6a4eec49b90 571733:529f8d79-fa75-4b25-a59f-1108e3af4818
node skills/pullprice/scripts/pullprice.mjs watch 479881:18d92035-36e3-489c-8f8c-b6a4eec49b90 571733:529f8d79-fa75-4b25-a59f-1108e3af4818 --days 30
```

## Reading the results

These are dated examples. Use the latest returned status and date. Count a market price only when the ID, printing and status match and the status is `quoted`. A `too_old` result has a null price. The date tells you when that record was last priced. A watchlist subtotal counts quoted products only. If the pair represents one card in your inventory, select one confirmed record before totaling your collection.

History summaries count observed averages, which can include asking prices. Zero observed days means no observation in that window. For larger batches, [estimate plan requirements](https://api.pull-price.com/pricing/estimate?products=10&refreshes=30&days=90) or [read the history API guide](https://api.pull-price.com/docs#batch-history).
