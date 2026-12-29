# Pokémon price API example for Japanese promos and VSTAR Universe

Which price belongs in your collection when a search returns two records for Hoopa 155/XY-P? On December 29, 2026, one record had a current market quote and the other had last updated in November. Copying the newer price across both would hide the stale record.

Use the links below to compare your card with the artwork, set, number and finish on each record. The two IDs are candidates for inspection. Keep your existing ID unless you confirm a different catalog entry. Leave an unresolved price blank.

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
