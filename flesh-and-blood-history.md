# Flesh and Blood card price history API in Python

Nuu, Alluring Desire and its Marvel version both say **MST001**. A collector number alone can give you the wrong price. [Compare both products without a key](https://api.pull-price.com/try?via=github&product=551458&compare=543928) or run the example locally with Python 3.10 or newer. It uses the standard library.

| Part the Mistveil | TCGplayer ID | Dec 1 observed USD average | Dec 30 market quote |
| --- | ---: | ---: | ---: |
| [Normal](https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-alluring-desire-mst001) | 551458 | $0.31 | $0.31 |
| [Marvel Cold Foil](https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-alluring-desire-marvel-mst001) | 543928 | $91.96 | $93.48 |

[December 2026 API snapshot](nuu-history-2026-12-30.json) from TCGplayer through TCGCSV. The history series records a daily average that can include listings. The market quote uses its own date and basis. Neither figure establishes a completed sale.

Using an agent? [Look up both products with the public MCP server](mcp/#find-flesh-and-blood-marvel-pairs) and follow the returned links to check dated quotes.

## Run the offline comparison

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
python3 fab_marvel.py MST001 --sample
```

The two series have four and eight recorded dates. Only December 1 has both averages. The example subtracts Normal from Marvel on that date, giving **$91.65**. It leaves missing amounts and differences as JSON null. Days without either observation are omitted. Decimal amounts are strings to preserve precision.

## Find a pair by printed number or TCGplayer ID

```sh
python3 fab_marvel.py DTD005
python3 fab_marvel.py 543928
```

The [December 30 directory](fab-marvel-2026-12-30.json) covers 133 pairs across 17 sets. The lookup works offline and returns the Normal product first, even if you start with the Marvel ID. Check both card links and the finish before using a price. The preview link fills in both IDs. Click the comparison button to load the charts.

Each pair has two products in one set with a shared collector number, matching names apart from the Marvel suffix, and distinct product IDs and card UUIDs. The headline printings at capture were Normal and Cold Foil. Other finishes and ambiguous groups are outside this sample. [Search the full catalog](https://api.pull-price.com/find?game=flesh-blood-tcg) for a missing card.

## Request the last 30 days

[Open the Nuu preview](https://api.pull-price.com/try?via=github&product=551458&compare=543928), submit both products and use the free key form below the charts to keep the selection. Set PULLPRICE_KEY in your local environment. Keep it out of chat, command arguments and source control.

```sh
python3 fab_marvel.py MST001 --history
```

This calls `GET /v1/history?tcgplayer_ids=551458,543928&days=30&observed_only=true` using the [Python client](pullprice.py). It checks the game, name, product ID, card UUID and printing before aligning values by UTC date. A changed identity stops the comparison. A run with no shared dates returns zero shared dates and no calculated differences.

For another pair, use its printed number or either numeric ID. If you use a Node.js agent, pass both verified IDs to the [standalone history client](mcp/README.md) locally. The public MCP server does not need your secret.

```sh
node mcp/history-report.mjs 551458 543928
```

For regular inventory updates, [export daily observations to CSV](uuid-history.md) or [check plan limits](https://api.pull-price.com/pricing) before increasing batch sizes.
