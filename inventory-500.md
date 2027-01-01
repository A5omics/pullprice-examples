# How many API requests does a 500-card refresh use?

**Five quote requests, or six calls with the Python client’s plan check.** This example refreshes 500 distinct TCGplayer products once a day. Copies of the same product share a lookup. No price history is requested.

## Check the cost offline

Run from the repository root with Python 3.10 or newer. Use a new filename for your sample so you keep any existing inventory.

```sh
python3 sample_500.py > pullprice-demo-500.csv
python3 watchlist.py pullprice-demo-500.csv --check
```

The [generator](sample_500.py) takes 497 distinct IDs from the [local directory](mcp/public-directory.json), adds Charizard ex and Fireball, and includes a deliberate unknown ID. Only Charizard ex asks for a specific finish. The other rows use each product’s headline printing.

| Request | One refresh | 31 daily refreshes |
| --- | ---: | ---: |
| Check remaining quota with `/v1/me` | 1 | 31 |
| Fetch five batches of 100 with `/v1/quotes` | 5 | 155 |
| Total before retries | 6 | 186 |

On the [Free plan](https://api.pull-price.com/pricing), 186 calls use 1.86% of 10,000 monthly requests. The monthly subscription cost for this example is $0. Budget 205 calls with a 10% retry allowance rounded up. A single retried batch adds one attempt. A product missing from a valid response stays in the report and triggers no automatic retry.

## Verify prices and inspect exclusions

[Get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your local environment. The client sends product IDs to PullPrice. It keeps quantities and requested finishes local. Run once with a new output path.

```sh
python3 watchlist.py pullprice-demo-500.csv --inventory -o prices-500.csv
python3 market_coverage.py --report prices-500.csv --explain
```

On January 1, 2027 UTC, the test key recorded one successful plan check and five successful quote calls. The market subtotal was **$12,651.48 for 491 of 500 copies**. The full total was null. This is a Pokémon-heavy test sample. Its 98.2% coverage cannot predict coverage for your collection.

| Excluded status | Copies | What to do |
| --- | ---: | --- |
| `too_old` | 6 | Recheck after the next feed update. |
| `reference_only` | 1 | Keep the archived amount with its original date. |
| `regional_only` | 1 | Keep the EUR trend outside the USD subtotal. |
| `unknown_product` | 1 | Verify the ID in the [card finder](https://api.pull-price.com/find). |

The [default filter](https://api.pull-price.com/coverage#price-types) accepts market prices up to seven UTC days old. Current results will change. For daily history use the [history calculator](https://api.pull-price.com/pricing/estimate?products=500&refreshes=31&days=30). Its batch limits differ from the 100-ID quote limit.

[Compare the monthly cost of running a feed and using an API](cost.md) for a 1,000-product history dashboard.
