# Add trading card price history to TCGCSV and Lorcast imports

[Import a Pokémon market price into n8n](n8n/README.md) using a public checklist. Check the exact printing and UTC date without a key.

For a spreadsheet or database import, [export daily averages by productId and subTypeName](tcgcsv-history.md). Run a two-card example offline before connecting your API key.

## Check product IDs and printings offline

How many products will PullPrice look up for a file with multiple finishes? Run this with Node.js 20+ from the [examples repository](README.md). No key, network connection or package install is needed for the check.

```sh
node join.mjs tcgcsv magic catalog-finishes.json --check
```

```json
{"source":"tcgcsv","game":"magic","rows":3,"ready":3,"distinctProducts":2,"reusedRows":1,"planLookup":false,"issues":[]}
```

The [Magic sample](catalog-finishes.json) has three rows. The Normal and Foil rows for product 189034 share one lookup. The adapter checks each finish separately when results arrive. **Ready means eligible to look up.** It doesn't confirm the game, printing, price or available history.

For your own file, save the cached JSON locally and run the matching command.

```sh
node join.mjs tcgcsv pokemon prices.json --check
node join.mjs lorcast lorcana-tcg cards.json --check
```

| Output | What to do |
|---|---|
| `issues[].index` | Locate the row by its zero-based position in the input array. |
| `missing_id` | Verify the TCGplayer product ID against the source. Never substitute a collector number. |
| `check_printing` | Restore the missing or blank TCGCSV `subTypeName` from the source. Never assume Normal. |
| `distinctProducts` | Zero needs no request. One or two fit in one history request before retries. |
| `planLookup` | Above two products the live adapter first checks the account for batch size and remaining requests. |

**For an agent handling a private catalog**, run only the offline check first. Report counts and issue indexes. Leave the file and key on the user's machine. If authorized to fetch history, [connect the catalog](#connect-a-cached-catalog) and keep unmatched rows out of totals. A missing ID takes precedence over a missing printing. The adapter skips both before contacting PullPrice, even if another row uses the same ID.

## Preview price history from a TCGCSV or Lorcast file

[Compare both Dodrio printings in your browser](https://api.pull-price.com/try?via=github&product=565454&compare=516654) or generate the same link from [catalog-pokemon.json](catalog-pokemon.json). No API key is needed. From the examples directory, run this with Node.js 20+.

```sh
node join.mjs tcgcsv pokemon catalog-pokemon.json --preview
```

Open `preview` and choose **Show prices**. Both cards are Dodrio 085/165. Check **565454** for Prize Pack Cosmos Holo and **516654** for Pokémon 151. A carried price is not a new observation. For a store-price example, [try the Magic pair](https://api.pull-price.com/try?via=github&product=107019&compare=189034). A retailer can have a price even when the market chart is empty.

For larger files, choose one or two zero-based row indexes. The link follows your selection order. For example, compare the third row with the first, or select one Lorcast row.

```sh
node join.mjs tcgcsv magic catalog-finishes.json --preview 2 0
node join.mjs lorcast lorcana-tcg cards.json --preview 0
```

The command builds a link locally. Opening it shares the selected product IDs with PullPrice. It leaves your file, notes and key on your machine. Keep using `--check` when reporting private counts. Agents should get permission before sharing or opening preview links. Two finishes of one ID share a single preview. The browser shows the headline printing, so check the set and finish before using prices.

### Import just the previewed rows

Open `signup` from the preview and set `PULLPRICE_KEY` locally. Replace `--preview` and its indexes with `--selected` followed by the printed `selection` value. For example, run these commands in Bash or Zsh to fetch just the two foil rows from the Magic sample.

```sh
node join.mjs tcgcsv magic catalog-finishes.json --preview 2 0
node join.mjs tcgcsv magic catalog-finishes.json --selected 2,0.14f59ff8344cbb9558c48672bbf34abf6b0fdb4651c19f5c04aef3e7769159ec
```

Expect indexes 2 and 0 in that order, with products 189034 and 107019. Each selection uses one history request before retries. Selecting two finishes of the same product keeps both rows while requesting that ID once. Without indexes, `--preview` includes all eligible rows for up to two distinct products. Check `selectedRows` before proceeding.

The selection checks the source, game, row positions, product IDs and TCGCSV finishes locally before sending a request. Run a fresh preview after editing those fields. The selection cannot authorize a request or replace your key. **Omitting both flags imports the entire file.**

<a id="test-a-collection-tracker"></a>

## Connect a cached catalog

Use Node 20+ with `PULLPRICE_KEY` set on your server. Save one card, an array or a JSON object with a `results` array. Start with a few rows to check your remaining requests. The [adapter](join.mjs) reads the file locally and sends the product IDs to PullPrice. It returns one result per input row with its original zero-based index.

| Source | File | Command |
|---|---|---|
| [Lorcast cards](https://lorcast.com/docs/api/cards) | A cached card with `tcgplayer_id` | `node join.mjs lorcast lorcana-tcg cards.json` |
| [TCGCSV price rows](https://tcgcsv.com/tcgplayer/3/1528/prices) | A cached price row with `productId` and `subTypeName` | `node join.mjs tcgcsv pokemon prices.json` |

For a quick server-side check, put this in a module alongside `join.mjs` and `tracker.mjs`.

```js
import { joinHistory } from './join.mjs'

const [elsa] = await joinHistory('lorcast', 'lorcana-tcg', [{tcgplayer_id:510153}])
const [mewtwo] = await joinHistory('tcgcsv', 'pokemon', [{productId:733754, subTypeName:'Holofoil'}])
for (const card of [elsa, mewtwo]) {
  console.log(card.name, card.status, card.printing, card.points.filter(p => p.observed && p.usd !== null).length)
}
```

In a December 27, 2026 UTC check, [Elsa](https://api.lorcast.com/v0/cards/1/207) had 10 observed days and Mewtwo had 27 in a 30-day window. Both returned 30 daily points. Keep the observation flag when plotting or calculating changes.

For Lorcast, the result is the product's headline printing. Verify it against the owned card before valuing a collection. TCGCSV requires an exact printing match. Missing IDs, a different game and mismatched TCGCSV printings return empty points. The adapter never guesses from names. Keep any Cardmarket EUR history separate.

## Match Magic retail prices by finish

Use the three-row [Magic sample](catalog-finishes.json) to test an import with two distinct products. Save [join.mjs](join.mjs), [tracker.mjs](tracker.mjs) and the JSON file together. With Node.js 20+ and a [free key](https://api.pull-price.com/signup?via=github) in your server environment, run the following command. It makes one batch request before retries.

```sh
node join.mjs tcgcsv magic catalog-finishes.json
```

On December 29, 2026, the API returned these retail references dated December 28. Each input matched two stores. The TCGplayer market price stayed null for all three rows.

| Product | Requested finish | Card Kingdom | Mana Pool |
| --- | --- | ---: | ---: |
| 107019 · Jace Beleren | Foil | $7.99 | $6.38 |
| 189034 · Nahiri, Storm of Stone | Normal | $0.39 | $0.45 |
| 189034 · Nahiri, Storm of Stone | Foil | $10.99 | $6.50 |

Read `retailReference.prices` with `retailReference.asOf`. For store references the adapter maps Normal to nonfoil and Foil to foil. It never maps Holofoil or Reverse Holofoil to Foil. A dated archive in `referenceQuote` must match both the TCGplayer product and the requested printing. A regional EUR reference needs an explicit matching finish. [Read the retail methodology](https://api.pull-price.com/docs#retail).

Use `status` to interpret the current quote. Even if the current USD price is missing, a matching headline printing can still have earlier `points`. When the finish cannot be confirmed, `check_printing` returns no points or prices. Check the ID and finish before importing. Never count store or archive values as current market prices.

### Flag older Magic store prices before importing

The TCGCSV adapter adds `retailFreshness` only when a store quote matches the requested finish. It counts UTC calendar days since `retailReference.asOf`. An age over two days sets `reviewRequired` to true. A future date stops the import. The adapter recalculates age on each call, including HTTP 304 responses. The original price and date remain available for review.

```js
import { readFile } from 'node:fs/promises'
import { joinHistory } from './join.mjs'

const rows = JSON.parse(await readFile('./catalog-finishes.json', 'utf8'))
const cards = await joinHistory('tcgcsv', 'magic', rows)
for (const card of cards) {
  if (!card.retailFreshness?.reviewRequired) continue
  console.log(card.tcgplayerProductId, card.printing,
    card.retailReference.asOf, card.retailFreshness.ageDays)
}
```

For example, a December 27 reference reaches three days on December 30 UTC. Check the store, finish and condition before relying on it. An empty review list does not establish stock. This field belongs to `join.mjs` and leaves the API response unchanged.

### Refresh a cached catalog

Create one join function per account in a long-running Node process. This example makes two requests before retries. Each checks authorization and counts toward quota. An unchanged second response can return HTTP 304 with no body. The adapter reapplies the local finish checks even then.

```js
import {readFile} from 'node:fs/promises'
import {createCatalogJoin} from './join.mjs'

const rows = JSON.parse(await readFile('catalog-finishes.json', 'utf8'))
const join = createCatalogJoin()
for (let pass = 0; pass < 2; pass++) {
  const cards = await join('tcgcsv', 'magic', rows, 90)
  console.table(cards.map(c => ({
    row: c.index, product: c.tcgplayerProductId, finish: c.printing,
    status: c.status, requested: c.requestedDays, returned: c.days,
    stores: c.retailReference?.prices.length ?? 0
  })))
}
```

Free caps a 90-day history request at 30 days. Check `windowLimited` and the actual observation dates. With more than two distinct products the tracker checks your plan and remaining quota before batching. [Compare plan limits for your refresh schedule](https://api.pull-price.com/pricing/estimate).

## Backfill a newly added card

Use [backfill.py](backfill.py) with Python 3.10+ and a server-side `PULLPRICE_KEY`. It prints JSON for review and leaves your database untouched. Set the retention floor with `--since` and the date the card was added with `--before`. The upper date is excluded. Repeat `--existing YYYY-MM-DD` to protect any saved dates for that exact product and printing.

```sh
python3 backfill.py 733754 --game pokemon --set "Jumbo Cards" --printing Holofoil \
  --since 2026-12-01 --before 2026-12-25 --existing 2026-12-01
```

Replace the example dates with recent dates. The endpoint returns the most recent 30 days on Free or up to 90 days on paid plans, then the script filters that window. Older ranges can return no candidates. Use `/v1/cards/{id}/history` for longer periods on eligible plans or to choose a different printing.

Check the product and set first. The script rejects set, game or printing mismatches, excludes carried prices and marks each row as backfilled. Only import observations into a separate USD series. A quote does not establish a completed sale. If your application requires a specific price basis for every historical day, keep these points separate from that series.

## Start with one known pair

Run `node tracker.mjs 629110 633104` to compare Nami from One Piece with Stitch from Disney Lorcana. Resolve each local printing to an exact TCGplayer product ID first. A name alone can span several sets and languages.

- **Adding history to an existing tracker** — Map your local card ID to a product ID. Group the returned points by product ID and printing. Store the date, USD value and observation flag. Keep the current quote's basis and date separate from the chart.
- **Backfilling a new installation** — Fetch the allowed window once. For a daily job request recent days, upsert by product, printing and date, and check for gaps after downtime. Reload the full window if the headline printing changes.
- **Comparing feeds** — Show USD and EUR separately. Compare like printings with like printings. Keep condition-specific prices separate from the product-level quote. Never infer an individual sale or an intraday high from a daily price.

## Exercise eight games

```sh
node tracker.mjs 737877 739355 732601 739047 738819 733754 735421 739557
```

These examples returned a quote and history in a live check on December 27, 2026 UTC. Coverage changes daily.

| TCGplayer product ID | Game | Example |
|---:|---|---|
| 737877 | Digimon | MirageGaogamon |
| 739355 | Flesh and Blood | Graphene Chelicera |
| 732601 | Disney Lorcana | Beast, Snowfield Troublemaker |
| 739047 | Magic | Sol Ring |
| 738819 | One Piece | Nami |
| 733754 | Pokémon | Mewtwo |
| 735421 | Star Wars Unlimited | Cassian Andor |
| 739557 | Yu-Gi-Oh! | Field Center Token |

## Exercise empty states

```sh
node tracker.mjs 738631 530697 999999999
```

In the same check, 738631 returned `no_quote`, 530697 returned `reference_only`, and 999999999 returned `unknown_product`. The first two may gain live prices. Only use a valid current quote in totals, preserve the as-of date and tell users how many rows were excluded.

[Try your own IDs](https://api.pull-price.com/try?via=github) · [Check your plan](https://api.pull-price.com/pricing?via=github)
