# TCGCSV price history in Node.js using productId and subTypeName

How do you add daily USD prices to a TCGCSV file without mixing card finishes? Use the game and `productId` to locate the product, then match `subTypeName` to the printing before exporting any dates. This example uses the [PullPrice history API](https://api.pull-price.com/docs) and Node.js 20+. It has no package dependencies.

## Try two Pokémon Dodrio 085/165 cards offline

```sh
git clone https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
node tcgcsv-history.mjs --sample
```

This reads the [December 1–30, 2026 snapshot](snapshots/dodrio-2026-12-30.csv) and [product mapping](dodrio.json) locally. No account or API request is needed. Both rows in the [TCGCSV sample](catalog-pokemon.json) say Holofoil. Joining on name, collector number and finish alone would combine two different products.

| Product | Pokémon printing | Dates with an observed average | Last day in the file |
|---|---|---:|---:|
| 565454 | Prize Pack Cosmos Holo | 20 of 30 | Blank |
| 516654 | Scarlet & Violet 151 | 26 of 30 | $0.28 |

Here is the last row for each card from the 60-row output.

```csv
row_index,productId,subTypeName,date_utc,observed,observed_avg_usd
0,565454,Holofoil,2026-12-30,0,
1,516654,Holofoil,2026-12-30,1,0.28
```

A blank means there is no observed daily average to report. Leave it null in your database. A carried price can still appear on a chart for that day. Filter for `observed = 1` and a nonempty average before calculating a trend. These are daily averages, distinct from a current market quote or an individual sale. [Chart both series in the notebook](pokemon-price-history.ipynb).

## Refresh both with a Free API key

[Preview the two Dodrio products and get a key](https://api.pull-price.com/try?via=github&product=565454&compare=516654#selected-api). Set `PULLPRICE_KEY` in your local environment. Keep it out of the command, client-side code and repository. Run the following from the examples directory.

```sh
node join.mjs tcgcsv pokemon catalog-pokemon.json --preview 0 1
node tcgcsv-history.mjs --selected pokemon catalog-pokemon.json 0,1.ff3e6593a3ce73ed039e9663fcfcf461be1a55f01a6ca61339fe747fc8e94474
```

The first command generates a local preview and selection. The second uses that selection to request the latest 30-day window in one batch before retries. Expect the dates and prices to change. To save the output, redirect it to a new file with `> dodrio-days.csv`. Shell redirection truncates an existing file even when a command fails.

## Use your own cached prices.json

1. Run `node join.mjs tcgcsv pokemon prices.json --check` and correct any missing IDs or finishes.
2. Run `node join.mjs tcgcsv pokemon prices.json --preview 0 1` with one or two zero-based row indexes. Confirm the game and printings. Copy the returned `selection` value.
3. Run `node tcgcsv-history.mjs --selected pokemon prices.json SELECTION` with that value. Replace `pokemon` in all three commands for another game. Only the selected product IDs and window go into the history query. The key travels in the authorization header.

Each output row keeps the original file index. Two selected finishes of one product share one lookup. If a selection changes, the finish cannot be represented safely in the CSV, or either row lacks matching history, the command stops before printing any CSV. [Inspect the JSON import](integrations.md#connect-a-cached-catalog) for individual row statuses and other price sources. For a larger catalog, review [batch sizes and request limits](https://api.pull-price.com/pricing) first.
