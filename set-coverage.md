# TCGplayer market price coverage by set

[Search online](https://api.pull-price.com/coverage/sets) · [Ask an MCP agent](mcp/#search-market-coverage-by-set) · [Download the 3,636-set CSV](set-index-2027-01-02.csv) · [Search offline with Python](set_index.py) · [Get a free key for live quotes](https://api.pull-price.com/signup?via=github)

On January 2, 2027 at 03:31 UTC, **2,044 of 3,636 sets** had eligible USD market quotes for at least 90% of their mapped products. Across 54 games, 366,520 of 457,303 distinct TCGplayer IDs qualified. The denominator counts each mapped product once, even with multiple finishes. Unmapped cards are outside this sample.

Game | Set | Set code | Eligible / mapped | Market coverage
---|---|---|---:|---:
Magic | FINAL FANTASY | fin-24219 | 642 / 644 | 99.69%
Pokémon | Scarlet & Violet 151 | mew-23237 | 214 / 215 | 99.53%
Flesh and Blood | Part the Mistveil | mst-23476 | 247 / 265 | 93.21%
Magic | Magic Encyclopedia 2005 (Salvat/Hachette) | psal-2989 | 1 / 1,674 | 0.06%

## Find sets for a collection tracker

Save the CSV and script together or use this repository. Python 3.10 or later works offline without packages or a key.

```sh
python3 set_index.py "final fantasy" --game magic
python3 set_index.py 151 --game pokemon
python3 set_index.py --game flesh-blood-tcg --min-market 90 --min-products 100
python3 set_index.py --code psal-2989 --json
```

The terminal shows up to 20 matches by eligible product count. JSON returns every matching row. Use the exact game and set code to pin a printing group. Thresholds apply before rounding.

## Read the price gaps

The snapshot replays the default [quote rules](https://api.pull-price.com/docs#quotes) on the catalog. Only `market` qualifies under the seven-day UTC limit. The columns from `market` through `neither` partition the products in each row. Asking prices, old or undated observations and unknown bases stay separate. After archived references, the last four columns count EUR trends alone, USD retail alone, both or neither, regardless of reference age.

For example, Magic Encyclopedia has 240 EUR-only references alongside just one eligible USD market product. Keep the other USD market values empty. Inspect both `regionalQuote` and `retailReference` independently on live results. A retail reference can appear even on a `no_quote` result. Check the finish and date before display.

## Earlier sample of recent sets


On January 1, 2027 at 12:39 UTC, **73 of 91 sampled set codes** had at least one eligible market quote. **40 reached 90% coverage** of their currently mapped product IDs. New products can lower this fraction even when every previous quote remains valid.

[Download all 91 rows](set-coverage-2027-01-01.csv) · [Compare whole games](quote-coverage.md) · [Check the live quote rules](https://api.pull-price.com/docs#quotes)

## Check a printing before you build a chart

The same set can contain usable quotes, listings and unpriced products. These ten examples were checked against the live API at 12:40 UTC. Recheck before using them. Results change as new observations arrive.

Set | TCGplayer ID | Default status | Eligible products / mapped IDs
---|---:|---|---:
ME06: Delta Reign | 726510 | quoted | 143 / 143
Mastery Pack Assassin | 711350 | quoted | 143 / 156
Mastery Pack Assassin | 711349 | not_market | 143 / 156
Star Trek | 706132 | quoted | 599 / 610
Star Trek | 706184 | no_quote | 599 / 610
Casella Re:Collection, Sky's Cantatrice | 737668 | quoted | 13 / 37
Casella Re:Collection, Sky's Cantatrice | 737669 | not_market | 13 / 37
Nauctis: The Sunken Realm | 733515 | quoted | 13 / 25
Nauctis: The Sunken Realm | 733519 | not_market | 13 / 25
Outbreak | 723486 | no_quote | 0 / 81

Try the two Mastery Pack Assassin products with a [free API key](https://api.pull-price.com/signup?via=github). Run this block in Bash or Zsh and paste the key at the hidden prompt. It uses one request.

```bash
(
  printf 'PullPrice API key: ' >&2
  IFS= read -rs pullprice_input || exit 1
  printf '\n' >&2
  printf 'Authorization: Bearer %s\n' "$pullprice_input" | \
    curl -q -sS --max-time 20 -f -H @- 'https://api.pull-price.com/v1/quotes?tcgplayer_ids=711350,711349'
)
```

Use the returned product ID, printing and date. For `quoted`, display the USD price with its basis. For `not_market`, the default policy rejected a listing. For `no_quote`, leave the market value blank. A missing market quote says nothing about whether a card has ever sold.

## How the sample was selected

We included set records with a catalog release timestamp in the previous 60 days or in the future, plus records created in the previous seven days. That includes older backfills. Catalog dates can change. Upcoming sets may have only some products mapped. A prerelease quote alone cannot establish release-day coverage.

Two of 93 codes had no mapped products and were excluded. Grand Archive uses rec-skl-24905 for the products also cataloged under rec-sky-24905. The Riftbound Bundles feed rftb-24977 updates singles under older codes. Neither empty code represents a separate set of unpriced singles.

Each mapped TCGplayer ID counts once under the API’s default product selection. We applied the default USD market policy to the headline printing, with an age limit of seven UTC days. Listings, stale observations and archive references do not count toward the numerator. The newest date belongs to the most recent eligible quote in the set. Individual products can be older. The denominator can include multiple products for one character and excludes unmapped cards. A high percentage cannot prove checklist completeness.
