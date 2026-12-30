# Price a Pokémon inventory with Node.js

A seller has two Latias cards, one Hoopa and one Pikachu. Can you show a collection value if one price is out of date? This example returns a subtotal for the three copies with fresh USD market prices and flags the fourth for review.

## Try four copies in one request

1. Save [inventory.mjs](inventory.mjs) and [inventory.json](inventory.json) in the same folder. Use Node.js 20 or newer. No packages are required.
2. [Get a free API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your server environment. Keep it out of the inventory file, browser and command arguments.
3. From that folder, run the command below.

```sh
node inventory.mjs inventory.json
```

On December 29, 2026, the [three Japanese Pokémon catalog lookups](pokemon-japan.md) produced these results for the sample inventory. Live prices and coverage can change.

| Product | Copies | Unit market price | Included USD |
| --- | ---: | ---: | ---: |
| Mega Tokyo’s Pikachu 268261 | 1 | Too old | — |
| Latias 571733 | 2 | $8.46 | $16.92 |
| Hoopa 602060 | 1 | $202.77 | $202.77 |

The result was `subtotalCents: 21969`, `quotedCopies: 3`, `excludedCopies: 1` and `complete: false`. A dashboard should display **$219.69 for 3 of 4 copies**. When every copy is excluded, the subtotal is null. Never substitute another printing or an asking price.

## Use your own data

Starting with a card page? [Import one or two PullPrice links](card-link.md) to fill the product ID, game, headline finish and card UUID. Confirm your copies before pricing them.

Supply a JSON array with one entry per inventory line. [Find the correct product](https://api.pull-price.com/find) and confirm the printing before you import it.

| Field | Value |
| --- | --- |
| productId | Numeric TCGplayer product ID |
| game | Exact PullPrice game code, such as pokemon-japan |
| printing | Exact headline finish, such as Holofoil |
| quantity | Integer from 1 to 1,000,000 |
| cardId | Optional PullPrice UUID. Include it to detect a changed catalog match. |

Duplicate lines count as separate holdings. Their product ID is requested only once. Quantities, finishes, UUIDs and local notes stay on your server. A mismatched game, UUID or printing leaves the line blank. See [finish-specific pricing](https://api.pull-price.com/foil-prices) for other finishes.

## Add a subtotal to your app

```js
import {valueInventory} from './inventory.mjs'
import {readFile} from 'node:fs/promises'

const rows = JSON.parse(await readFile('inventory.json', 'utf8'))
const report = await valueInventory(rows, {maxAgeDays: 2})
const usd = new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD'})
const amount = report.subtotalCents === null ? 'Unavailable' : usd.format(report.subtotalCents / 100)
console.log(amount, 'for', report.quotedCopies, 'of', report.copies, 'copies')
console.table(report.data.filter(row => row.status !== 'quoted'))
```

Choose 0 for today's UTC prices only, up to the default of 7 days. The client uses [market-only quotes](https://api.pull-price.com/docs#quotes) and checks the dates again after the last batch. History clients can return older headline prices and asking prices for analysis.

Each refresh costs one request per 100 distinct products, rounded up. For example, 1,250 products refreshed daily for 30 days use 390 requests before retries. [Check plan limits](https://api.pull-price.com/pricing) before scheduling larger jobs. If any batch fails, the command exits unsuccessfully without printing a subtotal. Keep your last successful report labeled with its original time.

[Chart the same inventory in Python](uuid-history.md#get-history-for-two-dodrio-printings) using the saved card UUIDs and expected finishes.
