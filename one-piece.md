# One Piece card lookup by printed number and release

No printed number? [Look up a DON!! card by name or event](one-piece-don.md) and keep the release and finish with the product ID.

Which Monkey.D.Luffy is OP05-119? The December 30, 2026 PullPrice catalog has **ten entries** with this number. Three belong to Awakening of the New Era. The number and foil finish alone cannot identify the artwork.

| OP-05 artwork | TCGplayer product ID | Check the card |
| --- | ---: | --- |
| Regular | 527024 | [Regular Luffy](https://pull-price.com/cards/onepiece/OP-05/monkey-d-luffy-119-op05-119) |
| Manga alternate art | 527026 | [Manga Luffy](https://pull-price.com/cards/onepiece/OP-05/monkey-d-luffy-119-alternate-art-manga-op05-119) |
| Alternate art | 530122 | [Check history](https://api.pull-price.com/try?via=github&product=530122) |

[Compare regular and manga Luffy price history](https://api.pull-price.com/try?via=github&product=527024&compare=527026). Select **Show prices**. A listing can appear in history even when the current market price is unavailable.

## Find all printings offline

From the repository root, run with Node.js 20 or newer. These searches need no API key, account, network or installed packages.

```sh
node one-piece.mjs OP05-119
node one-piece.mjs OP05-119 OP-05
node one-piece.mjs OP01-016 OP-05
```

The last search finds **Nami (SP), product 527035**. Her printed code begins with OP01 and the special printing appears in OP-05. Leave off the release to see all ten entries for OP01-016. Check each card link against the artwork and set before picking an ID. [Compare Nami (SP) and the Romance Dawn printing](https://api.pull-price.com/try?via=github&product=527035&compare=454534).

The [snapshot](one-piece-2026-12-30.json) contains 4,141 catalog entries for 2,152 distinct numbers in the OP01 through OP18 series across 41 releases. It includes reprints bearing a number in the form OP05-119. Other number formats, other languages outside this catalog and later additions may be absent. For more cards, use the [full catalog finder](https://api.pull-price.com/find). For one representative product per number, see the [OP-01 and OP-05 set checklists](https://api.pull-price.com/one-piece-set-tracker).

## Compare Nami OP01-016 price history in Python

Both [Nami SP from OP-05](https://pull-price.com/cards/onepiece/OP-05/nami-sp-op01-016) and [Nami from OP-01](https://pull-price.com/cards/onepiece/OP-01/nami-op01-016) say OP01-016 and Foil. Their observed daily averages on January 1, 2027 were **$469.11** and **$2.93** respectively. Using the printed number alone could give an inventory app the wrong price by $466.18 per copy.

Try the date comparison offline from this repository with Python 3.10+. It reads the bundled [Pokémon Dodrio history](snapshots/dodrio-2026-12-30.csv) so you can check a missing day without an account.

```sh
python3 compare_history.py --sample
```

The two Dodrio printings have 20 and 26 observed averages, with **16 shared dates**. December 30 has only one new observation. The last comparable day is December 29.

[Preview both Nami histories without a key](https://api.pull-price.com/try?via=github&product=527035&compare=454534). Select **Get a free key** on that preview to keep both products selected. To run the live comparison, set `PULLPRICE_KEY` privately in your environment.

```sh
python3 compare_history.py --inventory nami.json
```

[The script](compare_history.py) uses [pullprice.py](pullprice.py) for one 30-day batch request before retries. It verifies both TCGplayer IDs, PullPrice UUIDs, games and printings against [nami.json](nami.json). The January 2 check found **20 shared UTC dates** from 20 and 29 observed averages. The window moves daily.

Each `secondMinusFirstUsd` is the second product’s daily average minus the first on that same date. These averages may include asking prices. Quantities are ignored. Carried, missing and null prices are skipped. An empty `daily` array means there were no comparable dates. To compare another pair, supply two confirmed inventory rows in the same format or use [dodrio.json](dodrio.json) for a live Pokémon comparison.

## Compare two market prices without a key

Both of these Romance Dawn cards say **OP01-047** and **Foil**. Their artwork and product IDs differ. On January 1, 2027, the [parallel Trafalgar Law](https://pull-price.com/cards/onepiece/OP-01/trafalgar-law-047-parallel-op01-047) showed a $31.53 market price. The [regular printing](https://pull-price.com/cards/onepiece/OP-01/trafalgar-law-047-op01-047) showed $0.51. Grouping by number and finish would lose a $31.02 difference.

Run this from the repository root with Node.js 20 or newer. The first command lists the candidates offline. The second reads two public pages. It sends no API key.

```sh
node one-piece.mjs OP01-047 OP-01
node one-piece.mjs --compare OP01-047 453515 454571
```

Check each URL, release and headline finish against your cards. The tool checks both UUIDs, product IDs, releases and printed numbers against the directory. A mismatch or missing headline finish stops the comparison. Use the separate IDs even when both finishes match.

- Read each card’s `market.status` and `market.asOf`. Public pages can be cached. Only a verified USD market quote up to seven days old has a value in `market.marketUsdCents`.
- `secondMinusFirstUsdCents` is signed. The January 1 example gives **−3102**. Reversing the IDs gives **3102**. Zero means equal prices. Different dates, stale prices or a listing alone leave the difference and `comparisonDate` null.
- Open `comparisonPreview` to [chart the two products](https://api.pull-price.com/try?via=github&product=453515&compare=454571#selected-api). Choose **Show prices** or get a free key with both IDs selected. Daily averages can include asking prices.

For an app, import `comparePrintings` from [one-piece.mjs](one-piece.mjs) and pass the number and two confirmed numeric IDs in order. Use the returned `historyPath` with [the authenticated API](https://api.pull-price.com/docs#batch) for repeat requests. For inventory refreshes, use the quote workflow below.

## Refresh selected prices in one API call

After reviewing the two printings, save one copy of each to a new file. This step reads the two public card pages and verifies their IDs, release and printed number. It uses the headline finish on each page. Check that finish against your copy before continuing.

```sh
node one-piece.mjs --inventory OP05-119 527024 527026 > luffy.json
```

[Get a free API key](https://api.pull-price.com/signup?via=github) and set PULLPRICE_KEY privately in your environment. Run the [inventory example](inventory.md) to request market quotes dated within seven days.

```sh
node inventory.mjs luffy.json
```

Read each status and check excludedCopies before using subtotalCents. A low asking price alone leaves that item out of the subtotal. Confirm matching card IDs and finishes on every refresh.

## Using this from an agent

Import `variants` from `./one-piece.mjs` and pass the exact printed number, with leading zeros. Present the candidates to the user before selecting any. For entries marked `unique`, you can also pass one or two confirmed card URLs to [resolvePublicCardLinks](mcp/#identify-a-card-from-a-pullprice-link) for identity and history links. Use the inventory command above for current One Piece quotes.

Of the 4,141 catalog entries, 4,009 had a unique product ID at snapshot time. The other 52 shared an ID and 80 lacked one. Keep those entries for manual review. The tool omits price previews and refuses inventory export for them. A unique ID alone does not guarantee a market price.
