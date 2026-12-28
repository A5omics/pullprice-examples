# TCGplayer market price coverage by game

On December 28, 2026 at 13:58 UTC, **365,951 of 456,205 distinct product IDs (80.22%)** qualified for a USD market price under the default [PullPrice quotes rules](https://api.pull-price.com/docs#quotes). Another 61,352 had recent low asks. A listing tells you what a seller is asking. It stays out of the market percentage.

[Download all 54 games as CSV](quote-coverage-2026-12-28.csv) · [Check current catalog coverage](https://api.pull-price.com/coverage) · [Price your own CSV](https://api.pull-price.com/watchlist?via=github)

## What qualifies

A product counts once, using its headline printing, a positive TCGplayer market price and an observation from December 21 through 28 inclusive. The API measures age in whole UTC days. A requested finish can narrow the result further. This snapshot describes product coverage. Your mix of cards and quantities can give a different result.

For example, both Flesh and Blood products 551458 and 543928 carry collector number MST001. On this date 551458 was Normal at $0.31 and 543928 was Marvel Cold Foil at $93.48. A copy of one should never inherit the price of the other. [Inspect the sample output](https://api.pull-price.com/examples/inventory-2026-12-28.csv).

## Market prices, listings and gaps

**Market %** divides qualifying market prices by distinct product IDs. The counts from Market through Other add up to Products in each row.

| Game | Products | Market | Market % | Asks | Too old | Archive | No TCGplayer USD | Other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All games** | **456,205** | **365,951** | **80.22%** | **61,352** | **4,426** | **7,936** | **16,532** | **8** |
| Magic: The Gathering | 117,861 | 111,790 | 94.85% | 1,331 | 213 | 244 | 4,283 | 0 |
| Pokémon | 30,055 | 28,968 | 96.38% | 459 | 177 | 209 | 242 | 0 |
| Flesh and Blood | 10,907 | 9,115 | 83.57% | 1,329 | 84 | 125 | 254 | 0 |
| One Piece Card Game | 5,796 | 5,487 | 94.67% | 99 | 42 | 57 | 103 | 8 |
| Lorcana TCG | 3,644 | 3,621 | 99.37% | 4 | 3 | 4 | 12 | 0 |
| Akora | 2,226 | 79 | 3.55% | 457 | 6 | 1,097 | 587 | 0 |
| Alpha Clash | 2,297 | 455 | 19.81% | 1,452 | 76 | 76 | 238 | 0 |
| Argent Saga TCG | 973 | 31 | 3.19% | 750 | 16 | 69 | 107 | 0 |
| Bakugan TCG | 1,166 | 257 | 22.04% | 539 | 17 | 79 | 274 | 0 |
| Battle Spirits Saga | 1,841 | 735 | 39.92% | 877 | 54 | 133 | 42 | 0 |
| Cardfight Vanguard | 27,557 | 22,432 | 81.40% | 4,737 | 193 | 137 | 58 | 0 |
| Chrono Clash System | 97 | 7 | 7.22% | 1 | 41 | 46 | 2 | 0 |
| CookieRun Braverse TCG | 2,433 | 2,081 | 85.53% | 113 | 12 | 3 | 224 | 0 |
| Cyberpunk TCG | 554 | 510 | 92.06% | 13 | 1 | 0 | 30 | 0 |
| Digimon Card Game | 9,679 | 9,373 | 96.84% | 124 | 33 | 36 | 113 | 0 |
| Dragoborne | 671 | 39 | 5.81% | 333 | 9 | 47 | 243 | 0 |
| Dragon Ball Super CCG | 11,849 | 9,743 | 82.23% | 1,640 | 108 | 124 | 234 | 0 |
| Dragon Ball Super Fusion World | 4,639 | 4,380 | 94.42% | 185 | 36 | 15 | 23 | 0 |
| Dragon Ball Z TCG | 1,800 | 471 | 26.17% | 1,102 | 45 | 103 | 79 | 0 |
| Elestrals | 3,316 | 2,463 | 74.28% | 514 | 105 | 90 | 144 | 0 |
| Exodus TCG | 687 | 39 | 5.68% | 296 | 4 | 23 | 325 | 0 |
| Final Fantasy TCG | 5,713 | 5,501 | 96.29% | 156 | 32 | 8 | 16 | 0 |
| Force of Will | 14,029 | 6,057 | 43.17% | 7,154 | 110 | 287 | 421 | 0 |
| Future Card BuddyFight | 7,625 | 2,305 | 30.23% | 4,165 | 180 | 738 | 237 | 0 |
| Gate Ruler | 1,163 | 234 | 20.12% | 734 | 30 | 151 | 14 | 0 |
| Godzilla Card Game | 1,233 | 1,028 | 83.37% | 136 | 22 | 2 | 45 | 0 |
| Grand Archive | 6,066 | 4,231 | 69.75% | 1,420 | 142 | 91 | 182 | 0 |
| Gundam Card Game | 2,203 | 2,184 | 99.14% | 3 | 3 | 6 | 7 | 0 |
| Hellbreak | 311 | 0 | 0.00% | 0 | 0 | 0 | 311 | 0 |
| hololive OFFICIAL CARD GAME | 2,305 | 2,213 | 96.01% | 43 | 44 | 3 | 2 | 0 |
| Kryptik TCG | 3,194 | 62 | 1.94% | 481 | 50 | 808 | 1,793 | 0 |
| Lightseekers TCG | 1,930 | 8 | 0.41% | 740 | 12 | 266 | 904 | 0 |
| MetaX TCG | 746 | 167 | 22.39% | 473 | 15 | 68 | 23 | 0 |
| MetaZoo | 3,144 | 1,103 | 35.08% | 1,539 | 25 | 166 | 311 | 0 |
| Munchkin CCG | 590 | 21 | 3.56% | 329 | 57 | 129 | 54 | 0 |
| Naruto Card Game | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | 0 |
| Palworld OFFICIAL CARD GAME | 729 | 593 | 81.34% | 130 | 2 | 0 | 4 | 0 |
| Pokemon Japan | 29,958 | 21,634 | 72.21% | 4,747 | 1,161 | 875 | 1,541 | 0 |
| Riftbound League of Legends Trading Card Game | 1,815 | 1,754 | 96.64% | 12 | 7 | 22 | 20 | 0 |
| Rush of Ikorr | 2,249 | 465 | 20.68% | 985 | 45 | 0 | 754 | 0 |
| Shadowverse Evolve | 8,010 | 6,191 | 77.29% | 1,532 | 106 | 77 | 104 | 0 |
| Sorcery Contested Realm | 3,261 | 3,019 | 92.58% | 206 | 15 | 15 | 6 | 0 |
| Star Wars Destiny | 2,240 | 452 | 20.18% | 1,341 | 33 | 110 | 304 | 0 |
| Star Wars Unlimited | 9,788 | 9,310 | 95.12% | 222 | 89 | 23 | 144 | 0 |
| The Caster Chronicles | 837 | 141 | 16.85% | 559 | 35 | 58 | 44 | 0 |
| Transformers TCG | 716 | 599 | 83.66% | 102 | 7 | 8 | 0 | 0 |
| Union Arena | 7,584 | 7,356 | 96.99% | 98 | 53 | 23 | 54 | 0 |
| UniVersus | 8,542 | 5,445 | 63.74% | 2,713 | 124 | 146 | 114 | 0 |
| Warhammer Age of Sigmar Champions TCG | 1,169 | 22 | 1.88% | 589 | 3 | 10 | 545 | 0 |
| Weiss Schwarz | 32,517 | 21,689 | 66.70% | 8,828 | 591 | 760 | 649 | 0 |
| WIXOSS | 4,607 | 1,864 | 40.46% | 2,319 | 78 | 180 | 166 | 0 |
| WoW | 4,672 | 1,965 | 42.06% | 2,497 | 26 | 148 | 36 | 0 |
| YuGiOh | 47,138 | 46,235 | 98.08% | 706 | 52 | 35 | 110 | 0 |
| Zombie World Order TCG | 70 | 24 | 34.29% | 38 | 2 | 6 | 0 | 0 |

- **Asks** are low or mid listing prices that pass the date check. This sample had no mid asks. The default API response sets `price` to `null` for these rows.
- **Too old** includes any headline older than seven UTC days, even if it was a listing.
- **Archive** means a dated TCGplayer reference is available without a current headline.
- **No TCGplayer USD** means no usable TCGplayer headline or archive. Some products have a separate Cardmarket EUR trend or dated USD retailer listing.
- **Other** includes eight products with an unspecified basis. None failed the date format or future-date check.

The catalog had 456,342 card records. Of those, 108 lacked a usable TCGplayer product ID. Collapsing 29 additional records with shared IDs left 456,205 products. The API prefers a priced record and then the newest price date when it resolves an ID. These are counts of product IDs, so they differ from the daily card totals on the coverage page.

## Try your own inventory

Save [watchlist.py](watchlist.py) and [inventory.csv](inventory.csv) in the same directory. Python 3.10 or later works without extra packages. The first command is offline. For the second, [get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` privately in your environment.

```sh
python3 watchlist.py inventory.csv --check
python3 watchlist.py inventory.csv --inventory -o market.csv
```

The sample needs one quotes request. Check `status` alongside the requested and returned printing for every blank value. For 1,000 distinct products, the script uses ten price requests and one plan check before retries. [Compare history usage and plans](https://api.pull-price.com/watchlist?via=github#history).
