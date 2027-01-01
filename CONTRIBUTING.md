# Check a change in five minutes

From the repository root, pick the check for your change. Both use local fixtures and simulated requests. No API key, account or dependency install is needed.

## Python and inventory

Run `python3 --version` first. Use Python 3.10 or newer. If your Mac defaults to 3.9, substitute an installed interpreter such as `python3.13` in both commands.

```sh
python3 -B -m unittest test_market_coverage test_quotes
python3 -B market_coverage.py --sample
```

Expect `OK` and **14 of 15 copies quoted**. In the [dated sample](snapshots/inventory-2026-12-29.csv), Fireball (109258) has a regional EUR observation. It contributes no USD market price. Preserve the blank when computing totals. To reproduce a bug, add a synthetic row to a test in [test_market_coverage.py](test_market_coverage.py) and run the same command before and after your change. Keep historical exports intact.

## Server-side JavaScript

Use Node.js 20.3 or newer.

```sh
node --test javascript/client.test.mjs
```

Expect one passing test. The mock returns a missing product, a null price and a rate limit. Check that the ID stays in `missing`, the price remains null and the error preserves the retry delay without exposing the response body.

## Report a data error

[Open the public card data form](https://github.com/A5omics/pullprice-examples/issues/new?template=card-data.yml). Compare one product and finish on the same UTC date, in the same currency and on the same price basis. An asking price alone cannot confirm a market price.

For code changes, include the command, runtime version and a minimal synthetic example in your pull request. Never share real keys, logs, customer inventories or account details.
