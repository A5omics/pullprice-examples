# Convert TCGplayer product IDs to a PullPrice inventory in Python

Import up to 100 distinct TCGplayer products, including products beyond the seven free sample sets. One [quotes API request](https://api.pull-price.com/docs#quotes) before retries checks every ID and returns the headline printing. Save the IDs, game and finish locally so you can refresh prices and history without matching names again.

## Check the list offline

Use Python 3.10+ with the standard library. From a fresh terminal with Git, run

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
python3 product_inventory.py 517045 724662 630870
```

This prints the IDs, a signup link and the exact import command. It sends no requests and writes no files. The signup form can carry up to two IDs. For longer lists, the command keeps your selection on your computer.

You can also pass direct HTTPS TCGplayer product links in quotes. Only the numeric product ID is used. Link filters for language, condition and finish are ignored. A product can have multiple finishes. Use the [finish lookup](README.md#price-foil-and-reverse-holo-cards-by-exact-finish) to check a different one.

## Import the selected cards

[Get a free API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` privately in your environment. Keep it out of your command history, inventory file and chat.

```sh
python3 product_inventory.py --save cards.json 517045 724662 630870
```

The command prints a review with the name, set, collector number, finish and market status. Confirm the set, artwork and printing before tracking these cards. The saved file contains only `productId`, `cardId`, `game`, `printing` and `quantity`. Each quantity starts at one. Adjust it to your actual count. The repository ignores the default cards.json file. Keep any custom filenames private too.

The December 30, 2026 check of these three products returned the following results. The Riftbound card was outside the public sample.

| Product ID | Game | Headline finish | Observed dates in 30 days |
|---|---|---|---:|
| 517045 | Pokémon | Holofoil | 29 |
| 724662 | Riftbound | Foil | 12 |
| 630870 | Magic | Normal | 29 |

## Refresh the same cards

```sh
python3 uuid_prices.py --inventory cards.json
python3 uuid_history.py --inventory cards.json --days 30 --observed-only
```

[Current prices](uuid-prices.md) take one request for these three cards. Only qualifying USD market prices up to seven days old appear in the review. An asking price, stale quote or missing market amount stays blank. The inventory can still preserve a confirmed printing.

[History](uuid-history.md) uses one plan check and two history requests on Free for three cards, before retries. It excludes carried prices with this flag. Observations may include listing prices. Treat missing days as gaps. For a larger workload, [estimate the batch limits](https://api.pull-price.com/pricing) before scheduling refreshes.

## If the import stops

- A missing product or unknown finish stops the whole import. Check the reported IDs in the [card finder](https://api.pull-price.com/find).
- Repeated IDs, conflicting UUIDs and invalid links are rejected. Supply one ID per product.
- Existing files are never replaced. Choose a new filename in a writable directory on a filesystem that supports hard links.
- If the sample quickstart reports `outside_sample`, its `api.inventory` field contains the import command for the entire original list. Run that command from the repository root after reviewing the IDs. An agent should ask before writing local files or consuming quota unless authorized.
