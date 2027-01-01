# TCGplayer market price coverage by game

[Check market coverage by set](set-coverage.md) for 91 recent, upcoming and newly imported sets. Includes ten API examples from January 1, 2027.

On January 1, 2027 at 07:26 UTC, **366,457 of 457,303 distinct TCGplayer product IDs (80.13%)** qualified for a recent USD market quote under the [default PullPrice rules](https://api.pull-price.com/docs#quotes). Another 61,304 had a recent low asking price. The market percentage excludes listings.

[Download the 54-game CSV](quote-coverage-2027-01-01.csv) · [Previous snapshot](quote-coverage-2026-12-30.csv) · [Current catalog coverage](https://api.pull-price.com/coverage) · [Try two products](https://api.pull-price.com/try?via=github)

Since December 30 at 08:28 UTC the catalog gained 142 distinct products and 90 qualifying market quotes. The market share went from 80.14% to 80.13%. These are net changes between two snapshots taken during the daily refresh.

| Game | Change in products | Change in market prices | Change in recent asks | Change in stale prices |
| --- | ---: | ---: | ---: | ---: |
| Magic: The Gathering | +1 | +8 | -6 | +8 |
| Pokémon | 0 | 0 | -4 | +5 |
| Flesh and Blood | 0 | -2 | +4 | -2 |
| Pokemon Japan | 0 | -25 | 0 | +40 |
| Riftbound League of Legends Trading Card Game | +5 | +2 | 0 | 0 |

## Magic cards with other price references

Of the 4,279 Magic IDs without a TCGplayer USD headline or archive on January 1, 2027 at 07:33 UTC, **1,497** had another reference. [Download the breakdown across 48 affected sets](magic-references-2027-01-01.csv).

| Reference returned | Distinct IDs |
| --- | ---: |
| Cardmarket EUR trend alone | 1,337 |
| USD retail offers alone | 155 |
| Both | 5 |
| Neither | 2,782 |

For example, Plains (Godzilla Lands), TCGplayer ID 213820, returned both. Even when the API status is `regional_only`, check `retailReference` alongside `regionalQuote`. Keep store, finish, currency and observation date separate. The EUR observations were dated December 30, 2026. Retail dates ranged from December 27 through 30. None of these references enters the default USD market total.

[Try the offline sample valuation](sample-inventory.md) or [look up a product](https://api.pull-price.com/find).

## Estimate coverage for your game mix

Run [market_coverage.py](market_coverage.py) with Python 3.10+ and the [January 1 CSV](quote-coverage-2027-01-01.csv) beside it. Both examples run offline without an API key. Use the CSV’s `game` codes and count distinct product IDs once per game.

```sh
python3 market_coverage.py magic=600 pokemon=300 flesh-blood-tcg=100
```

That mix gives a **94.15% catalog benchmark** and ten batches of up to 100 IDs. The calculation weights each game’s fraction of qualifying products by your product count. It assumes your products resemble that game’s whole catalog. Rare promos or specific finishes can give very different results.

### See why prices might be missing

```sh
python3 market_coverage.py --breakdown magic=600 pokemon=300 flesh-blood-tcg=100
```

For 100 Flesh and Blood products, this mix estimates about 83 qualifying market prices and 12 recent low asks. For 600 Magic products, the largest gap is about 22 products without a TCGplayer USD price or archive. The `by_game` section separates listings, older observations, archive references and missing prices. Estimates use unrounded catalog counts. Rounding each result can cause small differences in the totals.

If you already have PullPrice card IDs, [check up to 100 saved UUIDs in one request](uuid-prices.md). Use inventory mode to require a specific finish.

## Measure a priced inventory

Run the command below with the [five-row sample export](snapshots/inventory-2026-12-29.csv) from this repository. The summary counts the quotes present in the file at export time. It does not refresh prices.

```sh
python3 market_coverage.py --report snapshots/inventory-2026-12-29.csv
```

Four of five rows qualified, covering **14 of 15 copies (93.33%)**. Fireball had only a regional reference. Check `copies_by_game_and_status` for missing prices and mismatched printings. [Check your own inventory](#try-your-own-inventory) to measure actual coverage.

## Diagnose missing prices offline

Run this check on the sample, then replace the file path with your own inventory export. It reads the CSV locally and makes no API requests.

```sh
python3 market_coverage.py --report snapshots/inventory-2026-12-29.csv --explain
```

Look under `unpriced_rows`. Each entry includes its CSV line, product ID, number of copies, status and a next step. In this sample, Fireball (109258) only has a regional reference. Keep its EUR trend separate from USD totals. For a printing mismatch, compare the requested and returned finishes in the [card finder](https://api.pull-price.com/find) before changing any IDs. The checker never fills a missing price or changes the source file.

## What qualifies

A product counts once, using its headline printing, a positive TCGplayer market price and an observation from December 25, 2026 through January 1, 2027 inclusive. The API measures age in whole UTC days. A requested finish can narrow the result further.

Two Flesh and Blood products share collector number MST001. In the December 29 inventory export, 551458 was Normal at $0.31 and 543928 was Cold Foil at $93.48. Use the exact product ID and printing to tell them apart.

## Market prices, listings and gaps

**Market %** divides qualifying market prices by distinct product IDs. The counts from Market through Other add up to Products in each row.

| Game | Products | Market | Market % | Asks | Too old | Archive | No TCGplayer USD | Other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All games** | 457,303 | 366,457 | 80.13% | 61,304 | 4,622 | 8,018 | 16,899 | 3 |
| Magic: The Gathering | 117,868 | 111,776 | 94.83% | 1,341 | 230 | 242 | 4,279 | 0 |
| Pokémon | 30,055 | 28,963 | 96.37% | 453 | 189 | 208 | 242 | 0 |
| Flesh and Blood | 10,907 | 9,100 | 83.43% | 1,340 | 91 | 124 | 252 | 0 |
| One Piece Card Game | 6,041 | 5,737 | 94.97% | 99 | 44 | 55 | 103 | 3 |
| Lorcana TCG | 3,644 | 3,621 | 99.37% | 4 | 3 | 4 | 12 | 0 |
| Akora | 2,226 | 79 | 3.55% | 457 | 6 | 1,156 | 528 | 0 |
| Alpha Clash | 2,297 | 448 | 19.50% | 1,525 | 14 | 72 | 238 | 0 |
| Argent Saga TCG | 973 | 31 | 3.19% | 745 | 21 | 69 | 107 | 0 |
| Bakugan TCG | 1,166 | 257 | 22.04% | 539 | 17 | 79 | 274 | 0 |
| Battle Spirits Saga | 1,841 | 723 | 39.27% | 887 | 56 | 133 | 42 | 0 |
| Cardfight Vanguard | 27,557 | 22,436 | 81.42% | 4,737 | 193 | 135 | 56 | 0 |
| Chrono Clash System | 97 | 4 | 4.12% | 1 | 44 | 46 | 2 | 0 |
| CookieRun Braverse TCG | 2,433 | 2,079 | 85.45% | 114 | 13 | 3 | 224 | 0 |
| Cyberpunk TCG | 557 | 510 | 91.56% | 14 | 1 | 0 | 32 | 0 |
| Digimon Card Game | 9,765 | 9,392 | 96.18% | 134 | 33 | 36 | 170 | 0 |
| Dragoborne | 671 | 40 | 5.96% | 332 | 9 | 47 | 243 | 0 |
| Dragon Ball Super CCG | 11,849 | 9,718 | 82.02% | 1,671 | 104 | 122 | 234 | 0 |
| Dragon Ball Super Fusion World | 4,639 | 4,389 | 94.61% | 175 | 38 | 16 | 21 | 0 |
| Dragon Ball Z TCG | 1,800 | 470 | 26.11% | 1,100 | 48 | 103 | 79 | 0 |
| Elestrals | 3,316 | 2,484 | 74.91% | 514 | 85 | 90 | 143 | 0 |
| Exodus TCG | 687 | 39 | 5.68% | 296 | 4 | 23 | 325 | 0 |
| Final Fantasy TCG | 5,713 | 5,507 | 96.39% | 151 | 32 | 7 | 16 | 0 |
| Force of Will | 14,209 | 6,068 | 42.71% | 7,146 | 107 | 288 | 600 | 0 |
| Future Card BuddyFight | 7,625 | 2,379 | 31.20% | 4,089 | 183 | 740 | 234 | 0 |
| Gate Ruler | 1,163 | 246 | 21.15% | 723 | 29 | 151 | 14 | 0 |
| Godzilla Card Game | 1,233 | 1,070 | 86.78% | 116 | 20 | 2 | 25 | 0 |
| Grand Archive | 6,066 | 4,222 | 69.60% | 1,416 | 158 | 89 | 181 | 0 |
| Gundam Card Game | 2,203 | 2,184 | 99.14% | 3 | 3 | 6 | 7 | 0 |
| Hellbreak | 311 | 0 | 0.00% | 0 | 0 | 0 | 311 | 0 |
| hololive OFFICIAL CARD GAME | 2,305 | 2,215 | 96.10% | 40 | 45 | 3 | 2 | 0 |
| Kryptik TCG | 3,194 | 63 | 1.97% | 480 | 50 | 809 | 1,792 | 0 |
| Lightseekers TCG | 1,930 | 6 | 0.31% | 728 | 26 | 267 | 903 | 0 |
| MetaX TCG | 746 | 164 | 21.98% | 483 | 8 | 68 | 23 | 0 |
| MetaZoo | 3,144 | 1,112 | 35.37% | 1,525 | 30 | 167 | 310 | 0 |
| Munchkin CCG | 590 | 23 | 3.90% | 333 | 51 | 130 | 53 | 0 |
| Naruto Card Game | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | 0 |
| Palworld OFFICIAL CARD GAME | 729 | 632 | 86.69% | 93 | 0 | 0 | 4 | 0 |
| Pokemon Japan | 30,325 | 21,657 | 71.42% | 4,780 | 1,332 | 903 | 1,653 | 0 |
| Riftbound League of Legends Trading Card Game | 1,823 | 1,757 | 96.38% | 14 | 7 | 22 | 23 | 0 |
| Rush of Ikorr | 2,380 | 509 | 21.39% | 1,000 | 31 | 0 | 840 | 0 |
| Shadowverse Evolve | 8,010 | 6,215 | 77.59% | 1,510 | 106 | 75 | 104 | 0 |
| Sorcery Contested Realm | 3,261 | 3,018 | 92.55% | 205 | 17 | 15 | 6 | 0 |
| Star Wars Destiny | 2,240 | 446 | 19.91% | 1,346 | 34 | 110 | 304 | 0 |
| Star Wars Unlimited | 9,788 | 9,310 | 95.12% | 224 | 91 | 22 | 141 | 0 |
| The Caster Chronicles | 837 | 139 | 16.61% | 550 | 46 | 59 | 43 | 0 |
| Transformers TCG | 716 | 600 | 83.80% | 102 | 6 | 8 | 0 | 0 |
| Union Arena | 7,584 | 7,364 | 97.10% | 86 | 58 | 22 | 54 | 0 |
| UniVersus | 8,542 | 5,423 | 63.49% | 2,731 | 129 | 145 | 114 | 0 |
| Warhammer Age of Sigmar Champions TCG | 1,169 | 22 | 1.88% | 588 | 4 | 10 | 545 | 0 |
| Weiss Schwarz | 32,583 | 21,752 | 66.76% | 8,773 | 612 | 762 | 684 | 0 |
| WIXOSS | 4,607 | 1,851 | 40.18% | 2,330 | 81 | 185 | 160 | 0 |
| WoW | 4,672 | 1,951 | 41.76% | 2,507 | 30 | 149 | 35 | 0 |
| YuGiOh | 47,143 | 46,229 | 98.06% | 716 | 51 | 35 | 112 | 0 |
| Zombie World Order TCG | 70 | 24 | 34.29% | 38 | 2 | 6 | 0 | 0 |

- **Asks** are low or mid listing prices that pass the date check. This sample had no mid asks. The default API response sets `price` to `null` for these rows.
- **Too old** includes any headline older than seven UTC days, even if it was a listing.
- **Archive** means a dated TCGplayer reference is available without a current headline.
- **No TCGplayer USD** means no usable TCGplayer headline or archive. Some products have a separate Cardmarket EUR trend or dated USD retailer listing.
- **Other** includes three products with an unspecified basis. None failed the date format or future-date check.

The catalog had 457,440 card records. Of those, 108 lacked a usable TCGplayer product ID. Collapsing 29 additional records with shared IDs left 457,303 products. The API prefers a priced record and then the newest price date when it resolves an ID. These are counts of product IDs, so they differ from the daily card totals on the coverage page.

## Try your own inventory

Save [watchlist.py](watchlist.py) and [inventory.csv](inventory.csv) in the same directory. Python 3.10 or later works without extra packages. The first command is offline. For the second, [get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` privately in your environment.

```sh
python3 watchlist.py inventory.csv --check
python3 watchlist.py inventory.csv --inventory -o market.csv
python3 market_coverage.py --report market.csv
```

The sample needs one quotes request. Check `status` alongside the requested and returned printing for every blank value. For 1,000 distinct products, the script uses ten price requests and one plan check before retries. [Compare history usage and plans](https://api.pull-price.com/watchlist?via=github#history).
