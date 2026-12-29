# Trading card prices with MCP and Node.js

Connect a local Model Context Protocol client to PullPrice over stdio. Estimate your batch history costs without creating an account. Then [search for your own card](#search-your-own-catalog) and confirm a printing before asking for its USD market price.

## Try without a key

Use Node.js 22.12 or later and npm. From a fresh checkout of this repository on macOS or Linux, run

```sh
cd mcp
npm ci --ignore-scripts
node setup.mjs
```

The setup script downloads the [PullPrice server](https://api.pull-price.com/agents/pullprice-mcp.mjs), checks its SHA-256 against version 1.2.0 and refuses to overwrite an existing copy. Review the downloaded source. If the version has changed, check for an updated example.

```sh
node client.mjs
```

The client starts the local server, calls `estimateBatchHistory` twice and closes the connection. No AI model or model subscription is required. Each workload includes one plan check per refresh. At 30 refreshes per month these were the live estimates on December 29, 2026.

| Products | History | Calls/month | Lowest fitting plan | USD/month |
| ---: | ---: | ---: | --- | ---: |
| 2 | 30 days | 60 | Free | 0 |
| 10 | 90 days | 60 | Hobby | 7.99 |

[Estimate your own workload](https://api.pull-price.com/v1/estimate?products=10&refreshes=30&days=90) or [read the batch limits](https://api.pull-price.com/agents#history-limits). Running the example never starts a subscription.

## Estimate a custom workload

Pass the count of distinct TCGplayer product IDs (1–1,000,000), refreshes per calendar month (1–744) and days of history per refresh (1–90), in that order. No API key is required.

~~~sh
node client.mjs estimate 10 30 90
node client.mjs estimate 1000 60 30
~~~

The JSON response compares monthly calls, price and history limits across all plans. A null `plan` means none fits. This assumes full batches and one plan check per refresh. Budget separately for search, quotes, retries and other traffic. The estimate does not check how many days of observations exist for a particular card.

## Search and confirm a printing

[Get a free API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your local environment. Keep it out of chat, command arguments and source files. Run one of these examples.

```sh
node client.mjs charizard
node client.mjs cloud
node client.mjs nuu
```

Each command uses one `searchCards` request. Check the name, set, collector number, rarity and card link. A single collector number can have several matches. Choose a result with a numeric `tcgplayerProductId` and copy its PullPrice `id`. For example, if Charizard ex 199/165 from SV 151 has the following ID, run

```sh
node client.mjs charizard b1b6bda2-caae-44bb-82c8-36b77d75905f
```

This repeats the search and calls `getCurrentQuotes` once for the selected product. Check the returned printing and `asOf` date. Only market quotes up to seven days old qualify. Missing, excluded and mismatched cards return a null price. If the API selects another card sharing the product ID, the example reports `printing_mismatch`.

## Get 30 or 90 days of price history

After confirming the card ID, add a window in days. The first command returns a compact summary for an agent. The second returns dated points for a chart.

```sh
node client.mjs charizard b1b6bda2-caae-44bb-82c8-36b77d75905f 30
node client.mjs charizard b1b6bda2-caae-44bb-82c8-36b77d75905f 90 observations
```

Each command uses one search and one history request. Free returns up to 30 days. [Hobby](https://api.pull-price.com/signup?plan=hobby&via=github) and higher plans support up to 90. A 90-day request on Free reports `requestedDays: 90`, `days: 30` and `windowLimited: true`. It never upgrades the account.

The summary includes the first, last, lowest and highest observed daily USD averages with dates. These averages can include listings. Use the quote command above for a current market price. The date range includes carried days, so check `history.summary.observedCount` or `history.observations` for actual observations. Preserve gaps when charting. A missing product or printing mismatch returns null history.

## Search your own catalog

With your key set, pass a card name (3–80 characters, up to six words) and game code. Use only card details. Keep prompts and credentials out of the query. Narrow by exact set code and collector number, preserving leading zeros.

~~~sh
node client.mjs search "Charizard ex" --game pokemon
node client.mjs search "Charizard ex" --game pokemon --set mew-23237 --number 199/165
node client.mjs search "Cloud" --game magic --set fin-24219 --number 10
node client.mjs search "Nuu" --game flesh-blood-tcg --set mst-23476 --number MST001
~~~

Search returns up to five candidates. If `nextPage` is present and non-null, repeat the same search with `--page` and that number. Keep all filters and the page when confirming. Choose by printing details and card link. If you confirm the Charizard printing from the earlier example, these commands fetch its quote and history.

~~~sh
node client.mjs search "Charizard ex" --game pokemon --set mew-23237 --number 199/165 --id b1b6bda2-caae-44bb-82c8-36b77d75905f
node client.mjs search "Charizard ex" --game pokemon --set mew-23237 --number 199/165 --id b1b6bda2-caae-44bb-82c8-36b77d75905f --days 30 --view observations
~~~

Each confirmed command repeats the search and checks the selected card is still on that page before spending a second call. Use `--days 30` or `--days 90` for history. The default history view is `summary`.

Run `node client.mjs --help` for syntax or `node --test workflow.test.mjs` for offline tests. For agent configuration see the [MCP guide](https://api.pull-price.com/agents#mcp) and [OpenAPI schema](https://api.pull-price.com/agents/openapi.json).
