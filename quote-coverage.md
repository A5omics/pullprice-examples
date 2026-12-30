# TCGplayer market price coverage by game

On December 30, 2026 at 08:28 UTC, **366,367 of 457,161 distinct TCGplayer product IDs (80.14%)** qualified for a USD market price under the default [PullPrice quotes rules](https://api.pull-price.com/docs#quotes). Another 61,330 had recent low asks. Listings stay out of the market percentage.

[Download the 54-game CSV](quote-coverage-2026-12-30.csv) · [Previous snapshot](quote-coverage-2026-12-29.csv) · [Current catalog coverage](https://api.pull-price.com/coverage) · [Try two products](https://api.pull-price.com/try?via=github)

Between December 29 at 18:54 UTC and December 30 at 08:28 UTC, the catalog grew by 584 distinct IDs and qualifying market prices increased by 58. Coverage slipped from 80.23% to 80.14%. These are net changes across two snapshots taken at different points in the daily refresh.

| Game | Change in products | Change in market prices | Change in recent asks | Change in stale prices |
| --- | ---: | ---: | ---: | ---: |
| Magic: The Gathering | +6 | −27 | +22 | +6 |
| Pokémon | 0 | −2 | 0 | +2 |
| Flesh and Blood | 0 | −6 | +1 | +7 |
| Pokémon Japan | +367 | +82 | +86 | +39 |

## Estimate coverage for your game mix

Run [market_coverage.py](market_coverage.py) with Python 3.10+ and the [December 30 CSV](quote-coverage-2026-12-30.csv) beside it. Both examples run offline without an API key. Use the CSV’s `game` codes and count distinct product IDs once per game.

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

## What qualifies

A product counts once, using its headline printing, a positive TCGplayer market price and an observation from December 23 through 30 inclusive. The API measures age in whole UTC days. A requested finish can narrow the result further.

Two Flesh and Blood products share collector number MST001. In the December 29 inventory export, 551458 was Normal at $0.31 and 543928 was Cold Foil at $93.48. Use the exact product ID and printing to tell them apart.

## Market prices, listings and gaps

**Market %** divides qualifying market prices by distinct product IDs. The counts from Market through Other add up to Products in each row.

| Game | Products | Market | Market % | Asks | Too old | Archive | No TCGplayer USD | Other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All games** | **457,161** | **366,367** | **80.14%** | **61,330** | **4,582** | **7,946** | **16,933** | **3** |
| Magic: The Gathering | 117,867 | 111,768 | 94.83% | 1,347 | 222 | 243 | 4,287 | 0 |
| Pokémon | 30,055 | 28,963 | 96.37% | 457 | 184 | 209 | 242 | 0 |
| Flesh and Blood | 10,907 | 9,102 | 83.45% | 1,336 | 93 | 124 | 252 | 0 |
| One Piece Card Game | 6,041 | 5,734 | 94.92% | 99 | 45 | 57 | 103 | 3 |
| Lorcana TCG | 3,644 | 3,621 | 99.37% | 4 | 3 | 4 | 12 | 0 |
| Akora | 2,226 | 79 | 3.55% | 457 | 6 | 1,097 | 587 | 0 |
| Alpha Clash | 2,297 | 453 | 19.72% | 1,454 | 76 | 76 | 238 | 0 |
| Argent Saga TCG | 973 | 31 | 3.19% | 745 | 21 | 69 | 107 | 0 |
| Bakugan TCG | 1,166 | 257 | 22.04% | 539 | 17 | 79 | 274 | 0 |
| Battle Spirits Saga | 1,841 | 736 | 39.98% | 876 | 54 | 133 | 42 | 0 |
| Cardfight Vanguard | 27,557 | 22,471 | 81.54% | 4,698 | 195 | 137 | 56 | 0 |
| Chrono Clash System | 97 | 4 | 4.12% | 1 | 44 | 46 | 2 | 0 |
| CookieRun Braverse TCG | 2,433 | 2,080 | 85.49% | 111 | 15 | 3 | 224 | 0 |
| Cyberpunk TCG | 554 | 510 | 92.06% | 14 | 1 | 0 | 29 | 0 |
| Digimon Card Game | 9,763 | 9,376 | 96.04% | 125 | 34 | 36 | 192 | 0 |
| Dragoborne | 671 | 40 | 5.96% | 332 | 9 | 47 | 243 | 0 |
| Dragon Ball Super CCG | 11,849 | 9,741 | 82.21% | 1,644 | 107 | 123 | 234 | 0 |
| Dragon Ball Super Fusion World | 4,639 | 4,383 | 94.48% | 181 | 37 | 16 | 22 | 0 |
| Dragon Ball Z TCG | 1,800 | 469 | 26.06% | 1,100 | 49 | 103 | 79 | 0 |
| Elestrals | 3,316 | 2,466 | 74.37% | 509 | 107 | 90 | 144 | 0 |
| Exodus TCG | 687 | 39 | 5.68% | 296 | 4 | 23 | 325 | 0 |
| Final Fantasy TCG | 5,713 | 5,503 | 96.32% | 157 | 30 | 7 | 16 | 0 |
| Force of Will | 14,119 | 6,062 | 42.94% | 7,153 | 106 | 288 | 510 | 0 |
| Future Card BuddyFight | 7,625 | 2,352 | 30.85% | 4,118 | 180 | 741 | 234 | 0 |
| Gate Ruler | 1,163 | 231 | 19.86% | 738 | 29 | 151 | 14 | 0 |
| Godzilla Card Game | 1,233 | 1,037 | 84.10% | 144 | 22 | 2 | 28 | 0 |
| Grand Archive | 6,066 | 4,224 | 69.63% | 1,425 | 145 | 90 | 182 | 0 |
| Gundam Card Game | 2,203 | 2,184 | 99.14% | 3 | 3 | 6 | 7 | 0 |
| Hellbreak | 311 | 0 | 0.00% | 0 | 0 | 0 | 311 | 0 |
| hololive OFFICIAL CARD GAME | 2,305 | 2,214 | 96.05% | 41 | 45 | 3 | 2 | 0 |
| Kryptik TCG | 3,194 | 63 | 1.97% | 479 | 51 | 808 | 1,793 | 0 |
| Lightseekers TCG | 1,930 | 8 | 0.41% | 743 | 9 | 267 | 903 | 0 |
| MetaX TCG | 746 | 169 | 22.65% | 478 | 8 | 68 | 23 | 0 |
| MetaZoo | 3,144 | 1,106 | 35.18% | 1,534 | 27 | 167 | 310 | 0 |
| Munchkin CCG | 590 | 21 | 3.56% | 335 | 51 | 130 | 53 | 0 |
| Naruto Card Game | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | 0 |
| Palworld OFFICIAL CARD GAME | 729 | 620 | 85.05% | 105 | 0 | 0 | 4 | 0 |
| Pokemon Japan | 30,325 | 21,682 | 71.50% | 4,780 | 1,292 | 872 | 1,699 | 0 |
| Riftbound League of Legends Trading Card Game | 1,818 | 1,755 | 96.53% | 14 | 7 | 22 | 20 | 0 |
| Rush of Ikorr | 2,380 | 470 | 19.75% | 1,037 | 32 | 0 | 841 | 0 |
| Shadowverse Evolve | 8,010 | 6,203 | 77.44% | 1,520 | 106 | 77 | 104 | 0 |
| Sorcery Contested Realm | 3,261 | 3,019 | 92.58% | 206 | 15 | 15 | 6 | 0 |
| Star Wars Destiny | 2,240 | 438 | 19.55% | 1,354 | 34 | 110 | 304 | 0 |
| Star Wars Unlimited | 9,788 | 9,308 | 95.10% | 223 | 90 | 23 | 144 | 0 |
| The Caster Chronicles | 837 | 141 | 16.85% | 559 | 35 | 59 | 43 | 0 |
| Transformers TCG | 716 | 598 | 83.52% | 103 | 7 | 8 | 0 | 0 |
| Union Arena | 7,584 | 7,354 | 96.97% | 96 | 58 | 22 | 54 | 0 |
| UniVersus | 8,542 | 5,425 | 63.51% | 2,730 | 127 | 146 | 114 | 0 |
| Warhammer Age of Sigmar Champions TCG | 1,169 | 23 | 1.97% | 588 | 3 | 10 | 545 | 0 |
| Weiss Schwarz | 32,542 | 21,736 | 66.79% | 8,788 | 588 | 764 | 666 | 0 |
| WIXOSS | 4,607 | 1,869 | 40.57% | 2,314 | 79 | 185 | 160 | 0 |
| WoW | 4,672 | 1,971 | 42.19% | 2,490 | 27 | 149 | 35 | 0 |
| YuGiOh | 47,143 | 46,231 | 98.07% | 712 | 51 | 35 | 114 | 0 |
| Zombie World Order TCG | 70 | 24 | 34.29% | 38 | 2 | 6 | 0 | 0 |

- **Asks** are low or mid listing prices that pass the date check. This sample had no mid asks. The default API response sets `price` to `null` for these rows.
- **Too old** includes any headline older than seven UTC days, even if it was a listing.
- **Archive** means a dated TCGplayer reference is available without a current headline.
- **No TCGplayer USD** means no usable TCGplayer headline or archive. Some products have a separate Cardmarket EUR trend or dated USD retailer listing.
- **Other** includes three products with an unspecified basis. None failed the date format or future-date check.

The catalog had 457,298 card records. Of those, 108 lacked a usable TCGplayer product ID. Collapsing 29 additional records with shared IDs left 457,161 products. The API prefers a priced record and then the newest price date when it resolves an ID. These are counts of product IDs, so they differ from the daily card totals on the coverage page.

## Try your own inventory

Save [watchlist.py](watchlist.py) and [inventory.csv](inventory.csv) in the same directory. Python 3.10 or later works without extra packages. The first command is offline. For the second, [get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` privately in your environment.

```sh
python3 watchlist.py inventory.csv --check
python3 watchlist.py inventory.csv --inventory -o market.csv
python3 market_coverage.py --report market.csv
```

The sample needs one quotes request. Check `status` alongside the requested and returned printing for every blank value. For 1,000 distinct products, the script uses ten price requests and one plan check before retries. [Compare history usage and plans](https://api.pull-price.com/watchlist?via=github#history).
