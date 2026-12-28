# PullPrice examples for trading card collections

Add a USD price chart to a tracker, update an inventory CSV or check a price target in Google Sheets. Start with a TCGplayer product ID. Keep your own card catalog.

**[Try two cards without signing up](https://api.pull-price.com/try?via=github)** · [Get a free key](https://api.pull-price.com/signup?via=github) · [API docs](https://api.pull-price.com/docs?via=github) · [Coverage and status](https://api.pull-price.com/v1/status)

Already have a card database? [Join cached Lorcast cards or TCGCSV price rows to price history](integrations.md#connect-a-cached-catalog) using the product IDs in your existing data.

Adding a new card to a collection? [Fill earlier dates with Python](integrations.md#backfill-a-newly-added-card) while keeping your existing observations.

## Chart a card with Node.js

Use Node 20 or newer. Set `PULLPRICE_KEY` in your server environment. Keep it out of browser bundles, logs and source control. No packages to install.

```sh
node tracker.mjs 629110 633104
```

Or use the helper in a server-side module.

```js
import { loadCards } from './tracker.mjs'

const cards = await loadCards([629110, 633104], 90)
for (const card of cards) {
  if (card.status !== 'quoted') continue
  const observations = card.points.filter(p => p.observed && p.usd != null)
  console.log(card.name, card.printing, observations.length)
}
```

Free supports two cards per history request and up to 30 days. [Hobby](https://api.pull-price.com/signup?plan=hobby&via=github) supports ten and up to 90 days. The helper checks your plan, removes duplicates, splits large batches, and returns points in date order. New products can have short histories. See [integration patterns and test cases](integrations.md).

### Refresh a chart without transferring unchanged history

Keep one tracker per API key in a server process. Call it again when your dashboard refreshes.

```js
import { createTracker } from './tracker.mjs'

const read = createTracker()
const first = await read([517045, 630870], 30)
const latest = await read([517045, 630870], 30)
```

The tracker keeps up to 16 batches in memory. Repeating the same IDs, order and window sends the previous ETag. On a [304 response](https://api.pull-price.com/docs#conditional), the server sends no JSON body and you get a copy of the saved result. Plan checks and requests still count toward your quota. The example makes at most three attempts per request for short burst limits and temporary gateway failures. It stops on monthly quota exhaustion and never substitutes old data for an error.

## Reprice a CSV with Python

Use Python 3.10 or newer with `PULLPRICE_KEY` set. Replace [watchlist.csv](watchlist.csv) with your own product IDs and positive integer quantities. Keep the header. Only the product IDs go to the history endpoint. Quantities stay local.

```sh
python3 watchlist.py watchlist.csv > prices.csv
```

Read the date, price basis and status before totaling inventory. Archive references have separate columns. [Inspect a sample result](https://api.pull-price.com/examples/prices-2026-12-26.csv).

## Watch targets in Google Sheets

In a blank private spreadsheet, name the tab `Watchlist`. Paste this into A1 with columns A through J empty.

```text
=IMPORTDATA("https://api.pull-price.com/sheets/demo.csv")
```

[Open the setup guide](https://api.pull-price.com/sheets?via=github) to replace the sample with your private formula. Anyone with that link can read your saved products and targets. Rotate or revoke it on your dashboard. Keep your API key out of the spreadsheet.

For optional daily email, copy [PriceAlerts.gs](PriceAlerts.gs) into Extensions → Apps Script in a sheet only you can edit. Save and refresh the sheet. Choose PullPrice → Enable daily price alerts and review Google's requested permissions. Choose Check now for the first report or Stop alerts to remove the trigger. Checks run during the 9 a.m. hour in the script's time zone. They fetch the private feed directly, so a cached sheet can show different data. Google sends new matches to the account that enabled alerts, subject to its quotas. After replacing the link, paste the new formula and enable alerts again.

## Data limits

Check the printing and date before using a price. A low or mid ask is a listing. An unspecified quote lacks a verified price type. A daily observation need not represent a sale. Carry-forward points are marked `observed: false`. Missing prices stay missing. Check [plans](https://api.pull-price.com/pricing?via=github) and [terms](https://api.pull-price.com/terms) for your use case.
