# TCGplayer market price coverage by game

[Check market coverage by set](set-coverage.md) across 3,636 sets in 54 games. Search offline by name, set code or minimum coverage with [Python](set_index.py).

On January 2, 2027 at 01:36 UTC, **366,501 of 457,303 distinct TCGplayer product IDs (80.14%)** qualified for a recent USD market quote under the [default PullPrice rules](https://api.pull-price.com/docs#quotes). Another 61,261 had a recent low asking price. The market percentage excludes listings.

[Download the 54-game CSV](quote-coverage-2027-01-02.csv) · [Previous snapshot](quote-coverage-2027-01-01.csv) · [Current catalog coverage](https://api.pull-price.com/coverage) · [Try two products](https://api.pull-price.com/try?via=github)

Compared with January 1 at 07:26 UTC, the product count stayed at 457,303 and 44 more products qualified for market pricing. The share rose from 80.13% to 80.14%. These snapshots were taken at different points in the daily refresh.

| Game | Change in products | Change in market prices | Change in recent asks | Change in stale prices |
| --- | ---: | ---: | ---: | ---: |
| Magic: The Gathering | 0 | +5 | -5 | 0 |
| Pokémon | 0 | +6 | -2 | -3 |
| Flesh and Blood | 0 | +8 | -4 | -2 |
| Pokemon Japan | 0 | +19 | +17 | -32 |
| Riftbound League of Legends Trading Card Game | 0 | +1 | -1 | 0 |

## Which missing prices have another reference?

Of 16,884 products without a USD headline or archive, **2,087** had a separate reference. [Download the breakdown by game](reference-coverage-2027-01-02.csv). Join on `game` and `measured_utc` to compare the two CSV files.

| Game | No TCGplayer USD | Cardmarket EUR alone | USD retail alone | Both | Neither |
| --- | ---: | ---: | ---: | ---: | ---: |
| Magic: The Gathering | 4,279 | 1,341 | 155 | 5 | 2,778 |
| Pokémon Japan | 1,652 | 586 | 0 | 0 | 1,066 |
| All other games | 10,953 | 0 | 0 | 0 | 10,953 |
| **All games** | **16,884** | **1,927** | **155** | **5** | **14,797** |

For an inventory app, show the currency, source, finish and date separately. A product marked `regional_only` can also have a `retailReference`. Check both fields and keep the market value blank. Counts indicate reference availability regardless of age. See the [January 1 Magic breakdown by set](magic-references-2027-01-01.csv) for the earlier snapshot.

[Try the offline sample valuation](sample-inventory.md) or [look up a product](https://api.pull-price.com/find).

## Estimate coverage for your game mix

Run [market_coverage.py](market_coverage.py) with Python 3.10+ and the [January 2 CSV](quote-coverage-2027-01-02.csv) beside it. Both examples run offline without an API key. Use the CSV’s `game` codes and count distinct product IDs once per game.

```sh
python3 market_coverage.py magic=600 pokemon=300 flesh-blood-tcg=100
```

That mix gives a **94.17% catalog benchmark** and ten batches of up to 100 IDs. The calculation weights each game’s fraction of qualifying products by your product count. It assumes your products resemble that game’s whole catalog. Rare promos or specific finishes can give very different results.

### See why prices might be missing

```sh
python3 market_coverage.py --breakdown magic=600 pokemon=300 flesh-blood-tcg=100
```

For 100 Flesh and Blood products, this mix estimates about 84 qualifying market prices and 12 recent low asks. For 600 Magic products, the largest gap is about 22 products without a TCGplayer USD price or archive. The `by_game` section separates listings, older observations, archive references and missing prices. Estimates use unrounded catalog counts. Rounding each result can cause small differences in the totals.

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

A product counts once, using its headline printing, a positive TCGplayer market price and an observation from December 26, 2026 through January 2, 2027 inclusive. The API measures age in whole UTC days. A requested finish can narrow the result further.

Two Flesh and Blood products share collector number MST001. In the December 29 inventory export, 551458 was Normal at $0.31 and 543928 was Cold Foil at $93.48. Use the exact product ID and printing to tell them apart.

## Market prices, listings and gaps

**Market %** divides qualifying market prices by distinct product IDs. The counts from Market through Other add up to Products in each row.

| Game | Products | Market | Market % | Asks | Too old | Archive | No TCGplayer USD | Other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All games** | 457,303 | 366,501 | 80.14% | 61,261 | 4,653 | 8,003 | 16,884 | 1 |
| Magic: The Gathering | 117,868 | 111,781 | 94.84% | 1,336 | 230 | 242 | 4,279 | 0 |
| Pokémon | 30,055 | 28,969 | 96.39% | 451 | 186 | 207 | 242 | 0 |
| Flesh and Blood | 10,907 | 9,108 | 83.51% | 1,336 | 89 | 123 | 251 | 0 |
| One Piece Card Game | 6,041 | 5,738 | 94.98% | 100 | 45 | 54 | 103 | 1 |
| Lorcana TCG | 3,644 | 3,621 | 99.37% | 4 | 3 | 4 | 12 | 0 |
| Akora | 2,226 | 79 | 3.55% | 457 | 6 | 1,156 | 528 | 0 |
| Alpha Clash | 2,297 | 447 | 19.46% | 1,525 | 15 | 72 | 238 | 0 |
| Argent Saga TCG | 973 | 31 | 3.19% | 745 | 21 | 69 | 107 | 0 |
| Bakugan TCG | 1,166 | 257 | 22.04% | 541 | 17 | 79 | 272 | 0 |
| Battle Spirits Saga | 1,841 | 724 | 39.33% | 885 | 58 | 132 | 42 | 0 |
| Cardfight Vanguard | 27,557 | 22,440 | 81.43% | 4,748 | 184 | 130 | 55 | 0 |
| Chrono Clash System | 97 | 4 | 4.12% | 1 | 44 | 46 | 2 | 0 |
| CookieRun Braverse TCG | 2,433 | 2,085 | 85.70% | 109 | 12 | 3 | 224 | 0 |
| Cyberpunk TCG | 557 | 510 | 91.56% | 14 | 1 | 0 | 32 | 0 |
| Digimon Card Game | 9,765 | 9,391 | 96.17% | 135 | 33 | 36 | 170 | 0 |
| Dragoborne | 671 | 39 | 5.81% | 333 | 9 | 47 | 243 | 0 |
| Dragon Ball Super CCG | 11,849 | 9,719 | 82.02% | 1,668 | 106 | 122 | 234 | 0 |
| Dragon Ball Super Fusion World | 4,639 | 4,385 | 94.52% | 174 | 43 | 16 | 21 | 0 |
| Dragon Ball Z TCG | 1,800 | 468 | 26.00% | 1,090 | 60 | 103 | 79 | 0 |
| Elestrals | 3,316 | 2,484 | 74.91% | 512 | 87 | 90 | 143 | 0 |
| Exodus TCG | 687 | 39 | 5.68% | 296 | 4 | 23 | 325 | 0 |
| Final Fantasy TCG | 5,713 | 5,521 | 96.64% | 138 | 31 | 7 | 16 | 0 |
| Force of Will | 14,209 | 6,030 | 42.44% | 7,184 | 107 | 288 | 600 | 0 |
| Future Card BuddyFight | 7,625 | 2,394 | 31.40% | 4,002 | 255 | 740 | 234 | 0 |
| Gate Ruler | 1,163 | 246 | 21.15% | 723 | 29 | 151 | 14 | 0 |
| Godzilla Card Game | 1,233 | 1,070 | 86.78% | 116 | 20 | 2 | 25 | 0 |
| Grand Archive | 6,066 | 4,221 | 69.58% | 1,417 | 158 | 89 | 181 | 0 |
| Gundam Card Game | 2,203 | 2,184 | 99.14% | 3 | 3 | 6 | 7 | 0 |
| Hellbreak | 311 | 0 | 0.00% | 0 | 0 | 0 | 311 | 0 |
| hololive OFFICIAL CARD GAME | 2,305 | 2,215 | 96.10% | 40 | 45 | 3 | 2 | 0 |
| Kryptik TCG | 3,194 | 63 | 1.97% | 480 | 50 | 809 | 1,792 | 0 |
| Lightseekers TCG | 1,930 | 6 | 0.31% | 728 | 26 | 267 | 903 | 0 |
| MetaX TCG | 746 | 164 | 21.98% | 483 | 8 | 68 | 23 | 0 |
| MetaZoo | 3,144 | 1,112 | 35.37% | 1,525 | 30 | 167 | 310 | 0 |
| Munchkin CCG | 590 | 23 | 3.90% | 333 | 51 | 130 | 53 | 0 |
| Naruto Card Game | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | 0 |
| Palworld OFFICIAL CARD GAME | 729 | 634 | 86.97% | 91 | 0 | 0 | 4 | 0 |
| Pokemon Japan | 30,325 | 21,676 | 71.48% | 4,797 | 1,300 | 900 | 1,652 | 0 |
| Riftbound League of Legends Trading Card Game | 1,823 | 1,758 | 96.43% | 13 | 7 | 22 | 23 | 0 |
| Rush of Ikorr | 2,380 | 509 | 21.39% | 1,000 | 31 | 0 | 840 | 0 |
| Shadowverse Evolve | 8,010 | 6,218 | 77.63% | 1,512 | 101 | 75 | 104 | 0 |
| Sorcery Contested Realm | 3,261 | 3,019 | 92.58% | 205 | 16 | 15 | 6 | 0 |
| Star Wars Destiny | 2,240 | 431 | 19.24% | 1,361 | 34 | 110 | 304 | 0 |
| Star Wars Unlimited | 9,788 | 9,313 | 95.15% | 221 | 91 | 22 | 141 | 0 |
| The Caster Chronicles | 837 | 139 | 16.61% | 550 | 46 | 59 | 43 | 0 |
| Transformers TCG | 716 | 600 | 83.80% | 102 | 6 | 8 | 0 | 0 |
| Union Arena | 7,584 | 7,364 | 97.10% | 87 | 57 | 22 | 54 | 0 |
| UniVersus | 8,542 | 5,420 | 63.45% | 2,734 | 129 | 145 | 114 | 0 |
| Warhammer Age of Sigmar Champions TCG | 1,169 | 22 | 1.88% | 588 | 4 | 10 | 545 | 0 |
| Weiss Schwarz | 32,583 | 21,778 | 66.84% | 8,772 | 599 | 759 | 675 | 0 |
| WIXOSS | 4,607 | 1,848 | 40.11% | 2,333 | 81 | 185 | 160 | 0 |
| WoW | 4,672 | 1,939 | 41.50% | 2,518 | 31 | 149 | 35 | 0 |
| YuGiOh | 47,143 | 46,238 | 98.08% | 707 | 52 | 35 | 111 | 0 |
| Zombie World Order TCG | 70 | 24 | 34.29% | 38 | 2 | 6 | 0 | 0 |

- **Asks** are low or mid listing prices that pass the date check. This sample had no mid asks. The default API response sets `price` to `null` for these rows.
- **Too old** includes any headline older than seven UTC days, even if it was a listing.
- **Archive** means a dated TCGplayer reference is available without a current headline.
- **No TCGplayer USD** means no usable TCGplayer headline or archive. Some products have a separate Cardmarket EUR trend or dated USD retailer listing.
- **Other** includes one product with an unspecified basis. None failed the date format or future-date check.

The catalog had 457,440 card records. Of those, 108 lacked a usable TCGplayer product ID. Collapsing 29 additional records with shared IDs left 457,303 products. The API prefers a priced record and then the newest price date when it resolves an ID. These are counts of product IDs, so they differ from the daily card totals on the coverage page.

## Try your own inventory

Save [watchlist.py](watchlist.py) and [inventory.csv](inventory.csv) in the same directory. Python 3.10 or later works without extra packages. The first command is offline. For the second, [get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` privately in your environment.

```sh
python3 watchlist.py inventory.csv --check
python3 watchlist.py inventory.csv --inventory -o market.csv
python3 market_coverage.py --report market.csv
```

The sample needs one quotes request. Check `status` alongside the requested and returned printing for every blank value. For 1,000 distinct products, the script uses ten price requests and one plan check before retries. [Compare history usage and plans](https://api.pull-price.com/watchlist?via=github#history).
