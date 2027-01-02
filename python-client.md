# Look up TCGplayer product IDs in Python with PullPrice

Install the command-line tool and Python client together. The wheel runs on Python 3.10 or later using only the standard library. Use a new virtual environment outside the examples checkout.

[Compare Python and Node.js price history](https://api.pull-price.com/clients) with two downloadable scripts that report the same fields for Charizard ex and Cloud.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install https://github.com/A5omics/pullprice-examples/releases/download/python-v1.1.0/pullprice-1.1.0-py3-none-any.whl
pullprice sample
pullprice sample-history
```

On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell. The [GitHub release](https://github.com/A5omics/pullprice-examples/releases/tag/python-v1.1.0) is the distribution source. Use the full URL above.

## Check live prices without a key

The sample looks up Charizard ex and Cloud by product ID. It downloads public set checklists and checks the name and collector number against the bundled directory. You can also check Flesh and Blood or compare two Pokémon printings.

```sh
pullprice sample 551458
pullprice sample 518689 487951
```

Use `products[].marketUsdCents` only for status `quoted`. Check `printing`, `asOf` and the source link. Missing prices stay null. A price of 250 cents means $2.50 USD.

The sample accepts up to ten distinct IDs across seven [public sets](https://api.pull-price.com/agents#public-mcp). If an ID falls outside the sample, the command exits with code 1 and prints the missing IDs and full-catalog commands. It withholds all prices and never uses a key automatically.

## Check 30 days of history without a key

`pullprice sample-history` reads the [fixed public response](https://api.pull-price.com/examples/history.json) for Charizard ex (517045, Holofoil) and Cloud (630870, Normal). It takes no IDs and ignores any key in your environment. [Compare the daily tables](https://api.pull-price.com/examples/history).

```python
from pullprice import get_sample_history

for card in get_sample_history():
    point = next((p for p in reversed(card["points"])
                  if p["observed"] and p["usd"] is not None), None)
    print(card["name"], card["printing"], point or "No observed average")
```

Points run oldest first. The newest reported daily USD average may include asking prices. A carried price is not a new observation. Missing averages stay null. Use `get_history([517045, 630870])` with your key for the same chart structure and your own product IDs.

## Batch quotes and price history

Open `api.signup` from the sample to keep one or two IDs selected, or [get a free key](https://api.pull-price.com/signup?via=gh-python). Set `PULLPRICE_KEY` through your local secret manager. Keep it out of code, chat and shell history. These commands use your plan.

```sh
pullprice find magic fin-24219 10
pullprice quotes 517045 630870 551458
pullprice history --days 30 --observed-only 517045 630870
```

The quotes command batches up to 100 distinct products per request. Read `price` in **USD**, only when `status` is `quoted`. Decimal amounts are JSON strings. Never substitute `sourcePrice` for an excluded listing or an old quote. For history, the two-ID example uses one request before retries. Larger lists also check plan limits. Daily averages can include listings. Keep gaps blank.

```python
from pullprice import get_quotes, get_history

ids = [517045, 630870]
for row in get_quotes(ids):
    if row["status"] == "quoted":
        print(row["tcgplayerProductId"], row["printing"], row["price"], row["asOf"])
    else:
        print(row["tcgplayerProductId"], row["status"])
charts = get_history(ids, days=30, observed_only=True)
```

[Find another product](https://api.pull-price.com/find) · [Review incomplete inventories](https://api.pull-price.com/examples#product-inventory) · [Estimate plan usage](https://api.pull-price.com/pricing/estimate)
