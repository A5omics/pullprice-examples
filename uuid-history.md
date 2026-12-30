# Batch card price history by PullPrice UUID in Python

## Pokémon TCG batch price history in Python

Two Dodrio cards have the same number **085/165** and the same Holofoil finish. Which one has more price observations? In the 30 days ending December 30, 2026, [Prize Pack Cosmos Holo](https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165) had **20** observed daily averages. [Scarlet & Violet 151](https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165) had **26**. On December 30, the first card carried a previous value forward. Only the second had a new observation, **$0.28**.

[Open the dated CSV](snapshots/dodrio-2026-12-30.csv) or [preview both histories](https://api.pull-price.com/try?via=github&product=565454&compare=516654) without a key. The CSV uses PullPrice’s TCGCSV / TCGplayer USD history. Averages may include listings. They do not establish completed sales.

### Export daily averages to CSV

From the repository root with Python 3.10+ and a [free key](https://api.pull-price.com/signup?via=github) set locally in `PULLPRICE_KEY`, run this command. It makes one batch request to `GET /v1/history` and creates a new file. Results move with the current UTC window.

```sh
python3 daily_history.py dodrio.json --days 30 --save prices.csv
```

[The exporter](daily_history.py) uses [uuid_history.py](uuid_history.py) and [pullprice.py](pullprice.py). It checks the game and printing in [dodrio.json](dodrio.json) for each UUID. To try your own cards, [save an inventory from card links](card-link.md#save-card-links-as-a-python-inventory) and replace `dodrio.json`. Omit `--save prices.csv` to stream CSV to standard output.

- Group by `card_id` and sort by `date_utc`. Plot only nonblank `observed_avg_usd` cells. Keep gaps even when a previous value exists.
- `observed=0` marks a carried day. An observed day can also lack an average. Empty, missing and mismatched series get one status row with a blank date and value.
- `days_returned` is the API window size. Check `window_limited` for plan reductions. Count numeric averages separately.

[Compare the same observations with MCP](mcp/README.md#compare-two-pokémon-printings).

## Use an existing card database

If you already save the `id` from `/v1/cards`, you can fetch daily history for several cards together. You do not need to convert them to TCGplayer product IDs. This example uses Python 3.10+ and the standard library.

For a current USD market price, [check up to 100 card UUIDs in one request](uuid-prices.md). Both scripts accept the same sample inventory.

## How many calls does a ten-card refresh take?

For ten distinct IDs and 30 days of history, the client first checks your plan and available requests. These counts assume successful requests with no retries.

| Plan | Cards per history batch | History requests | Plan check | Total requests |
| --- | ---: | ---: | ---: | ---: |
| Free | 2 | 5 | 1 | 6 |
| Hobby | 10 | 1 | 1 | 2 |
| Starter | 25 | 1 | 1 | 2 |
| Pro or Business | 50 | 1 | 1 | 2 |

With one or two IDs, the client skips the plan check. Free allows up to 30 days. The batch endpoint supports up to 90 days on other plans. [Estimate monthly requests](https://api.pull-price.com/pricing/estimate?products=10&days=30&refreshes=30#result) or [compare plans](https://api.pull-price.com/pricing).

## Get history for two Dodrio printings

[Compare these two cards without a key](https://api.pull-price.com/try?via=github&product=565454&compare=516654). Both are numbered 085/165. The first UUID identifies Prize Pack Cosmos Holo and the second identifies Scarlet & Violet 151.

[Get a free key](https://api.pull-price.com/signup?via=github) and set PULLPRICE_KEY privately in the environment. From the repository root, run

```sh
python3 uuid_history.py --ids 77946dc2-4d7c-4b7d-8b11-e3a1ce36c316 9f0a1519-ce0d-4b76-bfa0-49b5cfa1feb6 --days 30 --observed-only
```

Or use the [sample inventory](inventory.json) for three distinct cards. This mode checks the returned game and headline finish against every input row. The [One Piece variant tool](one-piece.md) and [card link importer](card-link.md) produce compatible JSON.

```sh
python3 uuid_history.py --inventory inventory.json --days 30
```

The UUID determines the card. Quantities, product IDs, games and expected finishes stay local. Identical selections share one series. Conflicting selections for the same UUID stop before the first network request.

## Refresh an existing chart

```python
import json
from uuid_history import history

with open("inventory.json", encoding="utf-8") as source:
    cards = json.load(source)

for row in history(cards, days=30, since="2026-12-25", observed_only=True):
    if row["windowLimited"]:
        print("Plan returned", row["days"], "days")
    if row["status"] != "ok":
        print(row["cardId"], row["status"])
        continue
    for point in row["points"]:
        print(row["cardId"], row["printing"], point["date"], point["avg"])
```

Replace the example date with the last UTC date you stored. The boundary is inclusive, so update existing rows by card ID, printing and date. The filter can only narrow the requested window. For a changing chart, periodically refresh the full window to pick up older corrections.

- Results follow the first occurrence of each UUID. Points run from oldest to newest. The Python function returns decimal USD amounts. The command prints those amounts as strings and unavailable values as null.
- `observed: false` means a carried-forward price. Even an observed daily average can reflect asking prices. Use [market-only quotes](inventory.md) for a current market valuation.
- `missing` means the ID was absent. `empty` means the card matched but had no points after filtering. Neither means zero. A game or printing mismatch returns its own status and no points.
- The client returns no partial list if a request fails or validation fails. Prior calls may still count toward quota.

Keep the [individual history endpoint](https://api.pull-price.com/docs#history) for graded cards, a specific alternate finish, longer windows and fields beyond daily average, minimum and observation status. For numeric TCGplayer IDs, use [get_history](README.md#get-card-price-history-with-python).
