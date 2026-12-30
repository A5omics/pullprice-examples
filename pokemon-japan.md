# Pokémon price API example for Japanese promos and VSTAR Universe

Which price belongs in your collection when a search returns two records for Hoopa 155/XY-P? On December 29, 2026, one record had a current market quote and the other had last updated in November. Copying the newer price across both would hide the stale record.

Use the links below to compare your card with the artwork, set, number and finish on each record. The two IDs are candidates for inspection. Keep your existing ID unless you confirm a different catalog entry. Leave an unresolved price blank.

For [Japanese Master Ball, Poké Ball and Mirror Foil prices](japanese-patterns.md), search the four-set pattern directory or [compare both Fan Rotom foils](https://api.pull-price.com/try?via=github&product=604599&compare=602547).

## Find Japanese Pokémon cards without a collector number

Two Japanese cards named Dunsparce have different TCGplayer IDs. The [DP2 deck card](https://pull-price.com/cards/pokemon-japan/dp2-25007/dunsparce) is **609124**. The [promotional card](https://pull-price.com/cards/pokemon-japan/pokemon-card-information-promoti-24198/dunsparce) is **617272**. On December 30, 2026, only the promo had a market quote. Using the name as a database key would assign a price to the wrong card.

[Compare both price histories without a key](https://api.pull-price.com/try?via=github&product=609124&compare=617272). Check both IDs and submit the form. A card can have no observed prices.

### Match Japanese Pokémon TCGplayer IDs to Cardmarket IDs

[Viridian Forest 068/054](https://pull-price.com/cards/pokemon-japan/sm10b-23704/viridian-forest-068-054) is TCGplayer **573596** and Cardmarket **557270**. The two numbers identify the same Japanese product on different marketplaces. Never send a Cardmarket ID directly to a TCGplayer lookup.

Run either command offline from the repository root with Python 3.10 or newer. Both return the same two cards in input order. The [December 30, 2026 directory](japanese-ids-2026-12-30.json) covers 421 products from 116 Japanese sets. It contains IDs and links only.

```sh
python3 japanese_ids.py 573596 574858
python3 japanese_ids.py --cardmarket 557270 551691
```

[Preview Viridian Forest and Altaria GX](https://api.pull-price.com/try?via=github&product=573596&compare=574858#selected-api) without a key. To check live USD market prices, set `PULLPRICE_KEY` locally and add `--live`. Each run accepts 1 to 100 distinct IDs and uses one PullPrice quote batch. An unknown ID stops the lookup before any request.

```sh
python3 japanese_ids.py --cardmarket 557270 551691 --live
```

If you have a [Cardmarket Pokémon price guide](https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_6.json), read your local file with `--guide`. This option also works offline without `--live`.

```sh
python3 japanese_ids.py 573596 574858 --guide price_guide_6.json --live
```

- `tcgplayerMarket.usd` is a market price up to seven UTC days old. Check `asOf` and `printing`. If the value is null, read `pullpriceStatus`. An ask or older observation stays out of this field.
- `cardmarketProductTrend.eur` is a product-level reference from your file. Check `guideCreatedAt` for the file date. It does not establish a sale date, a particular finish or an available listing. Missing trends, missing 30-day averages and competing finish values yield null.
- Keep the currencies separate. Neither the example nor the API converts this reference to USD. A missing value is unknown, never zero.

The sample starts with Japanese products whose US price was at least seven days old on December 30. It excludes explicit first editions and unlimited editions, multiple observed printings, conflicting expansion mappings and ambiguous ID matches. The match uses the Japanese set, collector number, name and a unique product in each catalog. Coverage can change. Review the linked card before assigning an inventory item.

ID mappings adapted from the [CardCorpus Pokémon dataset](https://github.com/cardcorpus/pokemon-card-dataset) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), filtered and joined to PullPrice card records and checked against the [Cardmarket product catalog](https://downloads.s3.cardmarket.com/productCatalog/productList/products_singles_6.json).

### Check Japanese Pokémon market prices and archived listings with Python

A listing is the amount a seller asks. A past market price tells you what was reported on its own date. Keep both separate from the current value of your collection.

From the repository root, use Python 3.10+ and set `PULLPRICE_KEY` locally. [Preview both Dunsparce cards and get a free key](https://api.pull-price.com/try?via=github&product=609124&compare=617272#selected-api). Keep the key out of chat and shell arguments. First confirm the sets with the offline search, then request prices.

```sh
python3 japanese_singles.py Dunsparce --exact
python3 japanese_quotes.py 609124 617272
```

[The report](japanese_quotes.py) uses [the Python API client](pullprice.py) to check up to 100 distinct IDs from this directory in one batch. The client may retry a temporary failure. Each card includes a link to verify the set and printing. Look at the individual observation’s `asOf` date, which can differ from `checkedUTC`.

| JSON field | When to use it |
| --- | --- |
| `currentMarket` | Only a `quoted` market price up to seven UTC days old. Confirm the finish before valuing your card. |
| `currentAsk` | A recent low or mid listing with status `not_market`. It does not establish a completed sale. |
| `archive` | A historical reference with status `reference_only`. Check `basis` for `market` or `low_ask`. |
| All three are null | Keep this item unpriced. Read `status` and review the card link. |

Amounts are in `usdCents`. Divide by 100 for dollars. If the set or name no longer matches the directory, the script stops so you can check the identity. For products outside the sample, use [the full card finder](https://api.pull-price.com/find).

#### How do I tell a historical market price from an asking price?

Try two cards from the Quick Starter Gift Set (Red Deck).

```sh
python3 japanese_quotes.py 672710 672711
```

On December 30, 2026, [Magnemite](https://pull-price.com/cards/pokemon-japan/quick-starter-gift-set-red-deck-24598/magnemite) had an archived market price of $10.00. [Magneton](https://pull-price.com/cards/pokemon-japan/quick-starter-gift-set-red-deck-24598/magneton) had an archived low ask of $12.00. Both observations came from the December 23 snapshot. Both returned `reference_only`, so neither amount belonged in a current market subtotal. Check the latest result in case a new price has arrived.

### Search offline with Python

[Download the December 30 directory](japanese-singles-2026-12-30.csv) and [the Python script](japanese_singles.py) into the same folder, or use the repository root. This sample covers 367 Japanese singles from 24 sets whose TCGplayer feed records lacked a collector number. Some physical cards still have a printed number. Compare the artwork and set before choosing a product ID. It contains product IDs, names, set codes and source links. Prices change, so the file leaves them out.

Run with Python 3.10 or newer. No packages, API key or network connection are needed for the search.

```sh
python3 japanese_singles.py Dunsparce --exact
python3 japanese_singles.py Dunsparce --set dp2-25007
python3 japanese_singles.py Pikachu --exact
```

The first search returns two candidates. The set filter narrows the second to one. The third returns three. An agent can read the JSON, show each candidate’s set and source URL, and ask which card matches. Only a two-result search returns `comparisonPreview`. A miss covers this sample alone. [Search the full catalog](https://api.pull-price.com/find) for other sets.

## Which Japanese Pikachu is TCGplayer product 609120?

**609120 is the DP2 deck Pikachu.** Entry Pack ’08 uses 609374 and World Hobby Fair uses 617301. Those three products have separate price histories. A name-only join can quietly put another card’s price in your inventory.

In the December 30 sample, 148 of 367 cards share their exact name with another product. The 61 repeated names include these four. Follow a product ID to inspect its source page.

| Card | Japanese release | TCGplayer ID |
| --- | --- | ---: |
| Pikachu | DP2: Bastiodon the Defender & Rampardos the Attacker Constructed Decks | [609120](https://pull-price.com/cards/pokemon-japan/dp2-25007/pikachu) |
| Pikachu | Entry Pack '08 | [609374](https://pull-price.com/cards/pokemon-japan/dp-24041/pikachu) |
| Pikachu | World Hobby Fair | [617301](https://pull-price.com/cards/pokemon-japan/world-hobby-fair-24200/pikachu) |
| Switch | Dialga LV.X Constructed Standard Deck | [609131](https://pull-price.com/cards/pokemon-japan/dp3-24050/switch) |
| Switch | Entry Pack '08 | [609370](https://pull-price.com/cards/pokemon-japan/dp-24041/switch) |
| Switch | DP2: Bastiodon the Defender & Rampardos the Attacker Constructed Decks | [609097](https://pull-price.com/cards/pokemon-japan/dp2-25007/switch) |
| Switch | Palkia LV.X Constructed Standard Deck | [609150](https://pull-price.com/cards/pokemon-japan/dp3-24051/switch) |
| Switch | Magmortar vs Electivire Deck Kit | [609172](https://pull-price.com/cards/pokemon-japan/dp4-24052/switch) |
| Switch | Heatran vs Regigigas Deck Kit | [609003](https://pull-price.com/cards/pokemon-japan/dp5-24039/switch) |
| Eevee | Pokemon Card Fan Club | [617347](https://pull-price.com/cards/pokemon-japan/pokemon-card-fan-club-24204/eevee) |
| Eevee | Neo Premium File 2 | [607848](https://pull-price.com/cards/pokemon-japan/npf2-24017/eevee) |
| Charmander | 64 Mario Stadium Best Photo Contest | [617268](https://pull-price.com/cards/pokemon-japan/64-mario-stadium-best-photo-cont-24197/charmander) |
| Charmander | Quick Starter Gift Set (Green Deck) | [672679](https://pull-price.com/cards/pokemon-japan/quick-starter-gift-set-green-dec-24597/charmander) |

### Look up a Japanese Pokémon product ID with Python

Use the same [script](japanese_singles.py) and [directory](japanese-singles-2026-12-30.csv) as the name search. This lookup works offline.

```sh
python3 japanese_singles.py --product 609120
```

For an agent importing a collection, keep the original ID with every row.

1. Check that `match.tcgplayerProductId` equals `requestedId`. If `match` is null, leave the row unresolved and use the returned `finder` link to search beyond this sample.
2. Cite `match.url` for the card identity. If the set disagrees with the inventory, ask the collector to confirm the printing. Never substitute a product from `sameName`.
3. Open `match.preview` to check the history. [Try the DP2 Pikachu](https://api.pull-price.com/try?via=github&product=609120). Verify the finish, date and quote type before reporting any price. The offline result contains no prices.

For recurring updates, [get a free key](https://api.pull-price.com/signup?via=github) and [refresh confirmed IDs in batches](README.md#refresh-trading-card-prices-in-one-python-request).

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
