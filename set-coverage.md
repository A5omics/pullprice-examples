# Which recent sets have usable TCGplayer market prices?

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
