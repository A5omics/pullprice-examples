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
