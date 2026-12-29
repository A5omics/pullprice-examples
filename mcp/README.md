# Trading card prices with MCP and Node.js

Connect a local Model Context Protocol client to PullPrice over stdio. Compare the cost of two price history workloads without creating an account. Then search for a Pokémon, Magic or Flesh and Blood card and confirm a printing before asking for its USD market price.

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

Edit the card filters in [workflow.mjs](workflow.mjs) to try your own catalog. Run `node --test workflow.test.mjs` for offline tests. For agent configuration see the [MCP guide](https://api.pull-price.com/agents#mcp) and [OpenAPI schema](https://api.pull-price.com/agents/openapi.json).
