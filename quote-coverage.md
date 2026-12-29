# TCGplayer market price coverage by game

On December 29, 2026 at 18:54 UTC, **366,309 of 456,577 distinct TCGplayer product IDs (80.23%)** qualified for a USD market price under the default [PullPrice quotes rules](https://api.pull-price.com/docs#quotes). Another 61,217 had recent low asks. Listings stay out of the market percentage.

[Download the 54-game CSV](quote-coverage-2026-12-29.csv) · [Previous snapshot](quote-coverage-2026-12-28.csv) · [Current catalog coverage](https://api.pull-price.com/coverage) · [Try two products](https://api.pull-price.com/try?via=github)

## Estimate coverage for your game mix

Run [market_coverage.py](market_coverage.py) with Python 3.10+ and the [December 29 CSV](quote-coverage-2026-12-29.csv) beside it. Both examples run offline without an API key. Use the CSV’s `game` codes and count distinct product IDs once per game.

```sh
python3 market_coverage.py magic=600 pokemon=300 flesh-blood-tcg=100
```

That mix gives a **94.17% catalog benchmark** and ten batches of up to 100 IDs. The calculation weights each game’s fraction of qualifying products by your product count. It assumes your products resemble that game’s whole catalog. Rare promos or specific finishes can give very different results.

## Measure a priced inventory

Run the command below with the [five-row sample export](snapshots/inventory-2026-12-29.csv) from this repository. The summary counts the quotes present in the file at export time. It does not refresh prices.

```sh
python3 market_coverage.py --report snapshots/inventory-2026-12-29.csv
```

Four of five rows qualified, covering **14 of 15 copies (93.33%)**. Fireball had only a regional reference. Check `copies_by_game_and_status` for missing prices and mismatched printings. [Check your own inventory](#try-your-own-inventory) to measure actual coverage.

## What qualifies

A product counts once, using its headline printing, a positive TCGplayer market price and an observation from December 22 through 29 inclusive. The API measures age in whole UTC days. A requested finish can narrow the result further.

Two Flesh and Blood products share collector number MST001. In the sample, 551458 was Normal at $0.31 and 543928 was Cold Foil at $93.48. Use the exact product ID and printing to tell them apart.

## Market prices, listings and gaps

**Market %** divides qualifying market prices by distinct product IDs. The counts from Market through Other add up to Products in each row.

| Game | Products | Market | Market % | Asks | Too old | Archive | No TCGplayer USD | Other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All games** | **456,577** | **366,309** | **80.23%** | **61,217** | **4,507** | **7,944** | **16,595** | **5** |
| Magic: The Gathering | 117,861 | 111,795 | 94.85% | 1,325 | 216 | 243 | 4,282 | 0 |
| Pokémon | 30,055 | 28,965 | 96.37% | 457 | 182 | 209 | 242 | 0 |
| Flesh and Blood | 10,907 | 9,108 | 83.51% | 1,335 | 86 | 125 | 253 | 0 |
| One Piece Card Game | 6,041 | 5,732 | 94.88% | 99 | 45 | 57 | 103 | 5 |
| Lorcana TCG | 3,644 | 3,621 | 99.37% | 4 | 3 | 4 | 12 | 0 |
| Akora | 2,226 | 79 | 3.55% | 457 | 6 | 1,097 | 587 | 0 |
| Alpha Clash | 2,297 | 453 | 19.72% | 1,454 | 76 | 76 | 238 | 0 |
| Argent Saga TCG | 973 | 31 | 3.19% | 746 | 20 | 69 | 107 | 0 |
| Bakugan TCG | 1,166 | 257 | 22.04% | 539 | 17 | 79 | 274 | 0 |
| Battle Spirits Saga | 1,841 | 736 | 39.98% | 876 | 54 | 133 | 42 | 0 |
| Cardfight Vanguard | 27,557 | 22,466 | 81.53% | 4,709 | 189 | 137 | 56 | 0 |
| Chrono Clash System | 97 | 7 | 7.22% | 1 | 41 | 46 | 2 | 0 |
| CookieRun Braverse TCG | 2,433 | 2,080 | 85.49% | 112 | 14 | 3 | 224 | 0 |
| Cyberpunk TCG | 554 | 510 | 92.06% | 14 | 1 | 0 | 29 | 0 |
| Digimon Card Game | 9,688 | 9,375 | 96.77% | 122 | 33 | 36 | 122 | 0 |
| Dragoborne | 671 | 40 | 5.96% | 332 | 9 | 47 | 243 | 0 |
| Dragon Ball Super CCG | 11,849 | 9,742 | 82.22% | 1,643 | 107 | 123 | 234 | 0 |
| Dragon Ball Super Fusion World | 4,639 | 4,382 | 94.46% | 183 | 36 | 16 | 22 | 0 |
| Dragon Ball Z TCG | 1,800 | 469 | 26.06% | 1,100 | 49 | 103 | 79 | 0 |
| Elestrals | 3,316 | 2,466 | 74.37% | 510 | 106 | 90 | 144 | 0 |
| Exodus TCG | 687 | 39 | 5.68% | 296 | 4 | 23 | 325 | 0 |
| Final Fantasy TCG | 5,713 | 5,503 | 96.32% | 155 | 31 | 8 | 16 | 0 |
| Force of Will | 14,119 | 6,044 | 42.81% | 7,171 | 106 | 288 | 510 | 0 |
| Future Card BuddyFight | 7,625 | 2,343 | 30.73% | 4,130 | 177 | 740 | 235 | 0 |
| Gate Ruler | 1,163 | 233 | 20.03% | 736 | 29 | 151 | 14 | 0 |
| Godzilla Card Game | 1,233 | 1,030 | 83.54% | 133 | 23 | 2 | 45 | 0 |
| Grand Archive | 6,066 | 4,227 | 69.68% | 1,423 | 144 | 90 | 182 | 0 |
| Gundam Card Game | 2,203 | 2,184 | 99.14% | 3 | 3 | 6 | 7 | 0 |
| Hellbreak | 311 | 0 | 0.00% | 0 | 0 | 0 | 311 | 0 |
| hololive OFFICIAL CARD GAME | 2,305 | 2,214 | 96.05% | 41 | 45 | 3 | 2 | 0 |
| Kryptik TCG | 3,194 | 63 | 1.97% | 480 | 50 | 808 | 1,793 | 0 |
| Lightseekers TCG | 1,930 | 8 | 0.41% | 743 | 9 | 267 | 903 | 0 |
| MetaX TCG | 746 | 167 | 22.39% | 473 | 15 | 68 | 23 | 0 |
| MetaZoo | 3,144 | 1,106 | 35.18% | 1,534 | 27 | 166 | 311 | 0 |
| Munchkin CCG | 590 | 21 | 3.56% | 335 | 51 | 130 | 53 | 0 |
| Naruto Card Game | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | 0 |
| Palworld OFFICIAL CARD GAME | 729 | 620 | 85.05% | 105 | 0 | 0 | 4 | 0 |
| Pokemon Japan | 29,958 | 21,600 | 72.10% | 4,694 | 1,253 | 872 | 1,539 | 0 |
| Riftbound League of Legends Trading Card Game | 1,818 | 1,755 | 96.53% | 14 | 7 | 22 | 20 | 0 |
| Rush of Ikorr | 2,249 | 470 | 20.90% | 1,030 | 31 | 0 | 718 | 0 |
| Shadowverse Evolve | 8,010 | 6,207 | 77.49% | 1,518 | 104 | 77 | 104 | 0 |
| Sorcery Contested Realm | 3,261 | 3,018 | 92.55% | 207 | 15 | 15 | 6 | 0 |
| Star Wars Destiny | 2,240 | 449 | 20.04% | 1,343 | 34 | 110 | 304 | 0 |
| Star Wars Unlimited | 9,788 | 9,308 | 95.10% | 223 | 90 | 23 | 144 | 0 |
| The Caster Chronicles | 837 | 141 | 16.85% | 559 | 35 | 59 | 43 | 0 |
| Transformers TCG | 716 | 598 | 83.52% | 103 | 7 | 8 | 0 | 0 |
| Union Arena | 7,584 | 7,356 | 96.99% | 97 | 55 | 22 | 54 | 0 |
| UniVersus | 8,542 | 5,426 | 63.52% | 2,732 | 124 | 146 | 114 | 0 |
| Warhammer Age of Sigmar Champions TCG | 1,169 | 23 | 1.97% | 588 | 3 | 10 | 545 | 0 |
| Weiss Schwarz | 32,542 | 21,738 | 66.80% | 8,786 | 587 | 763 | 668 | 0 |
| WIXOSS | 4,607 | 1,871 | 40.61% | 2,312 | 78 | 184 | 162 | 0 |
| WoW | 4,672 | 1,971 | 42.19% | 2,491 | 26 | 149 | 35 | 0 |
| YuGiOh | 47,138 | 46,235 | 98.08% | 706 | 52 | 35 | 110 | 0 |
| Zombie World Order TCG | 70 | 24 | 34.29% | 38 | 2 | 6 | 0 | 0 |

- **Asks** are low or mid listing prices that pass the date check. This sample had no mid asks. The default API response sets `price` to `null` for these rows.
- **Too old** includes any headline older than seven UTC days, even if it was a listing.
- **Archive** means a dated TCGplayer reference is available without a current headline.
- **No TCGplayer USD** means no usable TCGplayer headline or archive. Some products have a separate Cardmarket EUR trend or dated USD retailer listing.
- **Other** includes five products with an unspecified basis. None failed the date format or future-date check.

The catalog had 456,714 card records. Of those, 108 lacked a usable TCGplayer product ID. Collapsing 29 additional records with shared IDs left 456,577 products. The API prefers a priced record and then the newest price date when it resolves an ID. These are counts of product IDs, so they differ from the daily card totals on the coverage page.

## Try your own inventory

Save [watchlist.py](watchlist.py) and [inventory.csv](inventory.csv) in the same directory. Python 3.10 or later works without extra packages. The first command is offline. For the second, [get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` privately in your environment.

```sh
python3 watchlist.py inventory.csv --check
python3 watchlist.py inventory.csv --inventory -o market.csv
python3 market_coverage.py --report market.csv
```

The sample needs one quotes request. Check `status` alongside the requested and returned printing for every blank value. For 1,000 distinct products, the script uses ten price requests and one plan check before retries. [Compare history usage and plans](https://api.pull-price.com/watchlist?via=github#history).
