# Get current trading card prices by UUID in Python

Already storing the `id` from PullPrice? Check up to 100 distinct cards with one [cards request](https://api.pull-price.com/docs#cards) before retries. The script requests the game, name, TCGplayer product ID and headline market fields. It needs no product ID lookup or plan check.

## Compare two Pokémon cards

[Preview the two Dodrio cards without a key](https://api.pull-price.com/try?via=github&product=565454&compare=516654). Both are numbered 085/165. Their UUIDs distinguish Prize Pack Cosmos Holo from Scarlet & Violet 151.

[Get a free API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` privately on your server. From the repository root with Python 3.10 or later, run

```sh
python3 uuid_prices.py --ids 77946dc2-4d7c-4b7d-8b11-e3a1ce36c316 9f0a1519-ce0d-4b76-bfa0-49b5cfa1feb6
```

The script uses [pullprice.py](pullprice.py) for requests and [uuid_history.py](uuid_history.py) to validate identifiers. All three files use the standard library. Paste a single UUID into the [card finder](https://api.pull-price.com/find) to check the linked product in your browser.

## Check saved printings

```sh
python3 uuid_prices.py --inventory inventory.json
python3 uuid_prices.py --inventory inventory.json --max-age-days 0
```

The [sample inventory](inventory.json) includes English and Japanese Pokémon cards. Each row needs `cardId`, `game` and an exact `printing`. If you supply a numeric `productId`, it must match too. Only the UUIDs and field selection go into the request URL. Repeated UUIDs share a result, conflicting selections stop before a request, and quantities stay local. This reports prices per copy.

## Use the result in an app

```python
from uuid_prices import prices

for card in prices(["77946dc2-4d7c-4b7d-8b11-e3a1ce36c316"]):
    if card["status"] == "quoted":
        print(card["name"], card["printing"], card["priceUSD"], card["asOf"])
    else:
        print(card["cardId"], card["status"])
```

Only `quoted` rows have a usable `priceUSD`. The Python function returns a decimal amount. The command prints it as a JSON string. Other rows have a null price, including missing cards, printing mismatches, old observations and asking prices. An incomplete or contradictory response fails the whole batch.

A bare UUID selects the headline printing, which can change. Use inventory mode to enforce a particular finish. The default accepts TCGplayer USD market observations from today or the preceding seven UTC dates. Set `--max-age-days 0` for today only. This is a local check of the card response. The observation date can be earlier than the request date.

For a daily chart, [fetch price history with the same UUIDs](uuid-history.md). To track changes using confirmed product IDs and printings, use the [conditional quote watcher](README.md#refresh-trading-card-prices-in-one-python-request).
